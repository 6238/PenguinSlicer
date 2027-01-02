"""The update of a connector that runs, on real programs, with a PenguinSlicer and a simulated printer on
loopback. Which moments are idle ones is in src/run_loop/tests/updates.rs, and every wait in
src/update_when_idle.rs. What only these show is that one process hands its window, what was typed, its
pairing and its printer on to the next, and goes on itself when it cannot."""

import json
import os
import unittest

from programs import (BUILT, LATER, NAME, NOT_UPDATED, OTHER, OWN, RUNS, SYSTEM, THIRD, WINDOWS, ProgramCase, connector,
                      stand_in)
from relay_stand_in import Relay
from test_whole import INTERVALS, PRINTER, Whole

FILE = "/connector/" + SYSTEM
UPDATING = "The printer connector is updating itself"
LATEST = "2026-12-25T16:00:00Z"


class UpdateWhenIdle(ProgramCase):
    server_class = Relay
    printer, pair, pair_and_add = Whole.printer, Whole.pair, Whole.pair_and_add
    of_printer, stop = Whole.of_printer, Whole.stop
    #: More of the environment the connector is started with.
    more = {}

    def run_whole(self):
        return self.start("run", *INTERVALS, "--update-spread-seconds=0", **self.more)

    def publish(self, code, program, built):
        self.serve(code, program(code, built), built)
        # The sync that is held is answered, which names the newer program, and every later one at once:
        # the connector looks between two.
        self.server.let_go.set()
        self.server.say()

    def started(self):
        """The code id of each run so far."""
        return [report["fields"]["code_of"] for report in self.server.events()
                if report["event"] == "connector_started"]

    def first_syncs(self):
        """The first sync of each run so far."""
        first = {}
        for route, body in list(self.server.heard):
            if route == "sync":
                first.setdefault(body["boot"], body)
        return list(first.values())

    def noted(self, kind):
        return [report["fields"] for report in self.server.events()
                if report["event"] == "note" and report["fields"].get("kind") == kind]

    def test_it_goes_on_as_the_newer_program_and_that_one_as_the_next(self):
        process = self.pair_and_add(self.printer("nozzle_new_form"))
        for runs, (code, built) in enumerate(((OTHER, LATER), (THIRD, LATEST)), start=2):
            self.publish(code, connector, built)
            self.server.wait_until(lambda: len(self.first_syncs()) == runs)
            self.assertEqual(self.program.read_bytes(), self.server.program)
            [entry] = self.first_syncs()[-1]["printers"]
            # It is paired, holds its printer, and never told it as one that cannot be connected to.
            self.assertEqual(entry["printer"], PRINTER)
            self.assertNotEqual(entry["state"], "unreachable")
        self.assertEqual(self.server.asked.count(FILE), 2)

        self.server.job("j01234567", PRINTER, b"PK" + os.urandom(1000))
        ack = self.server.wait_for("jobs/j01234567/ack", process=process)
        self.assertTrue(ack["ok"], ack)
        status, said = self.stop(process)
        self.assertEqual((status, said.count(UPDATING), said.count(RUNS)), (0, 2, 3), said)
        self.assertNotIn(NOT_UPDATED, said)
        self.assertEqual(self.started(), [OWN, OTHER, THIRD])
        self.assertEqual([(taken["from_code"], taken["to_code"]) for taken in self.noted("update_taken")],
                         [(OWN, OTHER), (OTHER, THIRD)])
        if not WINDOWS:  # there each waits for the next, so its file stays until the next start
            self.assertEqual(self.files(), [NAME])

    def test_a_program_that_does_not_start_in_its_place_leaves_the_connector_running(self):
        bad = self.home / "bad"
        bad.write_bytes(self.installed[:4] + b"\0" * 5000)
        bad.chmod(0o755)
        self.more = {"STAND_IN": "spoils itself", "SPOILED_WITH": str(bad)}
        process = self.pair()
        self.publish(OTHER, stand_in, LATER)
        self.server.wait_until(lambda: len(self.first_syncs()) == 2)
        # It is idle again, and does not take the same program a second time.
        self.kept_idle()
        status, said = self.stop(process)
        self.assertEqual(status, 0, said)
        self.assertEqual((said.count(NOT_UPDATED), said.count(RUNS)), (1, 2), said)
        self.assertIn("the new one did not start", said)
        self.assertEqual((self.started(), self.server.asked.count(FILE)), ([OWN, OWN], 1))
        self.assertEqual((self.files(), self.program.read_bytes()), ([NAME], self.installed))

    def kept_idle(self):
        """More syncs, each a moment at which an idle connector would take a newer program."""
        syncs = len(self.server.heard)
        self.server.wait_until(lambda: [to for to, _ in self.server.heard[syncs:]].count("sync") > 5)

    def test_a_program_that_cannot_reach_penguinslicer_is_never_put_in_place(self):
        """The real program, which has no answer from the PenguinSlicer that answers the one that runs."""
        def current(request):
            if f"/{OTHER} " in request.headers["User-Agent"]:
                request.close_connection = True
                request.connection.close()
            else:
                request.answer(json.dumps(self.server.current()).encode())

        process = self.pair()
        self.server.answers["/connector/current"] = current
        self.publish(OTHER, connector, LATER)
        before = self.read_until(process, NOT_UPDATED, UPDATING)
        self.assertNotIn(UPDATING, before)
        self.kept_idle()
        status, said = self.stop(process)
        said = before + said
        self.assertEqual((status, said.count(NOT_UPDATED), said.count(UPDATING)), (0, 1, 0), said)
        self.assertIn("the new one cannot reach PenguinSlicer", said)
        self.assertEqual((self.started(), self.server.asked.count(FILE)), ([OWN], 1))
        self.assertEqual((self.files(), self.program.read_bytes()), ([NAME], self.installed))

    def test_a_program_that_only_the_header_calls_newer_is_not_taken(self):
        process = self.pair()
        self.serve(OTHER, connector(OTHER, BUILT), BUILT)
        signed = json.dumps(self.server.current()).encode()
        self.server.answers["/connector/current"] = lambda request: request.answer(signed)
        self.server.built = LATER
        self.server.let_go.set()
        self.server.say()
        before = self.read_until(process, NOT_UPDATED, UPDATING)
        self.assertIn("is not newer than this one", before)
        self.kept_idle()
        self.assertEqual(self.stop(process)[0], 0)
        self.assertEqual((self.started(), self.server.asked.count(FILE)), ([OWN], 0))
        self.assertEqual(self.files(), [NAME])

    @unittest.skipIf(WINDOWS or os.geteuid() == 0, "folder modes hold no one here")
    def test_a_file_that_cannot_be_replaced_leaves_the_connector_running(self):
        process = self.pair()
        newer = self.signed(connector(OTHER, LATER))
        self.addCleanup(self.folder.chmod, 0o700)
        self.folder.chmod(0o500)
        self.server.serve(OTHER, newer, LATER)
        self.server.let_go.set()
        self.server.say()
        before = self.read_until(process, NOT_UPDATED)
        self.assertIn("cannot be written to", before)
        status, said = self.stop(process)
        said = before + said
        self.assertEqual((status, said.count(NOT_UPDATED), said.count(RUNS)), (0, 1, 1), said)
        self.assertNotIn(FILE, self.server.asked)
        self.assertEqual(self.program.read_bytes(), self.installed)


if __name__ == "__main__":
    unittest.main()
