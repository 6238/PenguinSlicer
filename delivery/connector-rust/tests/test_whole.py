"""The whole program against the simulated printer: paired, given a printer, printing, answering a
warning, taking a camera picture and stopping a print, on this computer's own threads, clock and
sockets. The wire's tests hold each of these rules on the harness's clock: what only this shows is
that the parts `run` joins agree with each other and with this system."""

import base64
import json
import io
import os
import re
import unittest
import zipfile

import test_connections as connections
from programs import MAC, OWN, SYSTEM, ProgramCase
from relay_stand_in import FAMILY, P1_FAMILY, PRUSA_FAMILY, Relay

from simulator.prusalink import LOGIN, SimulatedPrusaLink  # test_connections puts its folder on the path

PRINTER = "p0123456789abcdef"
SERIAL, CODE = connections.SERIAL, connections.CODE
#: Short, so that the run waits on no interval (src/timing.rs).
INTERVALS = ("--pairing-offer-seconds=0.05", "--tick-seconds=0.02", "--sync-taking-seconds=0.05",
             "--start-poll-seconds=0.02", "--sync-printing-seconds=0.05",
             "--restart-jitter-seconds=0.05", "--retry-seconds=0.05", "--prusa-look-seconds=0.02",
             "--prusa-printing-look-seconds=0.02")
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
        said = process.communicate()[0]
        return process.returncode, said

    def pair_and_add(self, printer, family=FAMILY):
        """The connector paired by the code it shows, and the printer added from the page."""
        process = self.pair()
        self.server.printers = [{"printer": PRINTER, "name": "Shop H2S", "printer_family": family}]
        self.server.say(connection_changes=[{
            "id": "c0123456789abcdef", "printer": PRINTER, "add": True, "values": {
                "serial": SERIAL, "access_code": CODE,
                "address": f"127.0.0.1:{printer.mqtt_port},{printer.ftps_port}"}}])
        # `report_age_s` is there before any report is, counted from the first look.
        self.of_printer(process, lambda entry: entry.get("whole"))
        return process

    def pair(self):
        (self.home / "config.toml").unlink()
        self.server.serve(OWN, self.installed)
        status, said = self.run_it("pair", "--backend", self.server.address)
        self.assertEqual(status, 0, said)
        self.server.typed = re.search(r"Pairing code:  (\w{4}-\w{4})\n", said)[1].replace("-", "")
        process = self.run_whole()
        self.server.wait_for("sync", process=process)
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
        printer.wait_for(lambda: printer.started, None)
        ack = self.server.wait_for("jobs/j01234567/ack", process=process)
        self.assertTrue(ack["ok"], ack)
        self.assertEqual(printer.files, {ack["printer_file"]: data})
        watch = self.of_printer(process, lambda entry: entry.get("watching"))["watching"]
        self.assertEqual(watch["job"], "j01234567")

        printer.step()  # it pauses on a warning
        self.server.say(warning_answers=[{
            "id": "a0123456789abcdef", "printer": PRINTER, "watch": watch["id"], "answer": "ignore",
            "print_error": WARNING, "mark": MARK}])
        printer.wait_for(lambda: printer.warnings_answered, None)

        self.server.say(print_stops=[{"id": "s0123456789abcdef", "printer": PRINTER,
                                      "watch": watch["id"], "job": "j01234567"}])
        printer.wait_for(lambda: printer.stops, None)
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

    def test_a_p1_prints_from_its_card_and_its_file_is_removed(self):
        """What only this shows is one print in which the parts of `run` meet a P1's ways together: its
        whole report only when asked, changes alone after that, the file at the root of its card, and a
        finish that names no file."""
        printer = self.printer("p1_changes_only_print")
        process = self.pair_and_add(printer, P1_FAMILY)
        data = b"PK" + os.urandom(100_000)
        self.server.job("j01234567", PRINTER, data, print_from={"kind": "ams", "unit": 0, "slot": 1})
        ack = self.server.wait_for("jobs/j01234567/ack", process=process)
        name = "bracket-20261223-1200-j01234567.gcode.3mf"
        self.assertEqual((ack["ok"], ack["printer_file"]), (True, name), ack)
        self.assertEqual((printer.files, printer.started), ({name: data}, [name]))

        printer.step()
        going = self.of_printer(process, lambda entry: entry["state"] == "running"
                                and entry["printer_report"]["mc_percent"] == 27)
        self.assertEqual(going["watching"]["job"], "j01234567")
        # The name, the nozzle and the other slots came before: a change names none of them.
        report = going["printer_report"]
        self.assertEqual((report["subtask_name"], report["nozzle_diameter"], report["ams"]["tray_now"],
                          len(report["ams"]["ams"][0]["tray"])),
                         (name.removesuffix(".gcode.3mf"), "0.4", "1", 4))
        while printer.step():
            pass
        ended = self.of_printer(process, lambda entry: entry["state"] == "finished")
        # PenguinSlicer takes it for the end of the print it saw going (test_relay_deliveries.py).
        report = ended["printer_report"]
        self.assertEqual((report["gcode_state"], report["mc_percent"], report["subtask_name"]),
                         ("FINISH", 100, ""))

        self.server.remove = [{"printer": PRINTER, "file": name}]
        self.server.say()  # the sync that is held is answered, and so is the next, which may be held too
        printer.wait_for(lambda: printer.removals, None)
        self.server.say()
        self.of_printer(process, lambda entry: entry.get("removed") == [name])
        self.assertEqual((printer.files, printer.removals), ({}, [(name, "removed")]))
        status, said = self.stop(process)
        self.assertEqual((status, len(printer.started)), (0, 1), said)

    def test_what_run_joins_beside_a_print(self):
        """The harness's wiring (src/wire.rs) is another, so only this holds that `run` gives the held
        sync a thread of its own, passes the printer's messages on cleaned, takes the folders out of
        its reports, puts a light back at the stop, and looks at the network in an outage."""
        printer = self.printer("nozzle_new_form", camera={"video": "silent"})
        # Of a model not seen yet the printer's own answer goes into a report.
        process = self.pair_and_add(printer, {**FAMILY, "standing": "believed"})

        self.server.wait_until(lambda: self.server.holding)
        printer.publish({"gcode_state": "RUNNING", "gcode_file": "other.gcode.3mf"})
        self.server.wait_until(lambda: self.server.beside)

        printer.publish_message({"print": {"command": "push_status", "said": f"<{CODE}>"}})
        printer.publish_message({"info": {"command": "get_version", "module": [
            {"name": "ota", "product_name": "Bambu Lab X1", "sn": SERIAL, "said": str(self.home)}]}})

        def light():
            return {entry["node"]: entry["mode"] for entry in printer.status["lights_report"]}

        before = light()
        self.server.say(pictures_asked=[{
            "picture": "i0123456789abcdef", "printer": PRINTER, "camera": {
                "form": "rtsps", "port": printer.camera.port, "path": "/streaming/live/1"}}])
        printer.wait_for(lambda: light() != before, None)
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

    def test_a_prusa_is_added_prints_and_its_password_goes_nowhere(self):
        """The whole way of a Prusa's print through the program as it is run, and every place a person or
        PenguinSlicer reads: the modules' tests hold each rule alone."""
        password = LOGIN[1]
        link = SimulatedPrusaLink()
        # The file is found as soon as it is sent, and an ending stays.
        link.clock = lambda: 1000 if link.files else 0
        self.addCleanup(link.stop)
        link.start()
        process = self.pair()
        self.server.printers = [{"printer": PRINTER, "name": "Bench MK3S+", "kind": "prusa",
                                 "printer_family": PRUSA_FAMILY}]
        self.server.say(connection_changes=[{
            "id": "c0123456789abcdef", "printer": PRINTER, "add": True, "kind": "prusa", "values": {
                "address": f"127.0.0.1:{link.port}", "username": link.username, "password": password}}])
        added = self.server.wait_for("sync", lambda body: body.get("connection_changes"), process=process)
        self.assertEqual((added["connection_changes"][0]["results"],
                          added["connection_changes"][0]["serial_end"]), ({"add": "applied"}, "4242"))
        self.assertTrue((self.home / "prusa-printers.toml").exists())
        self.assertNotIn(PRINTER, (self.home / "config.toml").read_text(encoding="utf-8"))

        gcode = b"G1 X1 Y1\n" * 30_000
        sliced = io.BytesIO()
        with zipfile.ZipFile(sliced, "w", zipfile.ZIP_DEFLATED) as file:
            file.writestr("Metadata/plate_1.gcode", gcode)
        self.server.job("j01234567", PRINTER, sliced.getvalue())
        ack = self.server.wait_for("jobs/j01234567/ack", process=process)
        self.assertEqual((ack["ok"], ack["printer_file"]), (True, "bracket-20261223-1200-j01234567.gcode"))
        self.assertEqual((link.files, link.started), ({ack["printer_file"]: gcode}, [ack["printer_file"]]))
        while link.step():
            pass
        ended = self.of_printer(process, lambda entry: entry["state"] == "finished")
        self.assertEqual((ended["kind"], ended["file"]), ("prusa", ack["printer_file"]))

        # Refused from now on, which each of them tells in its own words.
        link.password = link.username
        self.of_printer(process, lambda entry: (entry.get("outage") or {}).get("case")
                        == "access_code_rejected")
        self.server.say(values_asked=[{"ask": "v0123456789abcdef", "printer": PRINTER}])
        values = self.server.wait_for("printer-values", process=process)["values"]
        self.assertEqual(values, {"address": f"127.0.0.1:{link.port}", "username": link.username,
                                  "password": password})
        status, said = self.stop(process)
        self.assertEqual(status, 0, said)
        said += self.run_it("status")[1]
        self.assertIn("PrusaLink did not accept the username and password", said)
        logs = "".join(file.read_text(encoding="utf-8") for file in (self.home / "logs").iterdir())
        told = json.dumps([one for one in self.server.heard if one[0] != "printer-values"])
        self.assertIn("/api/v1/status", told)
        for place, text in (("the log", logs), ("the screen", said), ("what is sent", told)):
            for secret in (password, "Digest username", "cnonce", "response="):
                self.assertNotIn(secret, text, place)

    def the_next_process_is_another_to_the_start_gate(self, printer):
        """The start gate tells two connectors with one token apart by `instance` alone, so two
        processes on one settings folder never send the same."""
        first = self.server.wait_for("jobs/j01234567/start")["instance"]
        process = self.run_whole()
        self.server.job("j01234568", PRINTER, b"PK" + os.urandom(1000))
        second = self.server.wait_for("jobs/j01234568/start", process=process)["instance"]
        self.assertRegex(second, "[0-9a-f]{16}")
        self.assertNotEqual(first, second)
        printer.wait_for(lambda: len(printer.started) == 2, None)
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
