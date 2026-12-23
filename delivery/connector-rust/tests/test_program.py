"""The program run whole: what it says it is, its commands, the settings' address, the lock it
shares with the Python connector, and the test build's end of the wire."""

import json
import os
import subprocess
import unittest
from pathlib import Path

import connector_python
from programs import ENDS, EXE, HANG_GUARD_S, NOT_UPDATED, OWN, RUN_TWICE, ProgramCase

NOT_BUILT = 69


class Program(ProgramCase):
    def test_it_says_which_code_it_is(self):
        status, said = self.run_it("version")
        self.assertEqual((status, said.splitlines()), (0, [
            f"penguinslicer-connector code {OWN}", "built 2026-12-23T16:00:00Z"]))

    def test_a_start_with_no_command_is_run(self):
        self.serve_own()
        for given in ((), ("run",)):
            with self.subTest(given):
                status, said = self.run_it(*given)
                self.assertEqual(status, NOT_BUILT)
                self.assertIn(ENDS, said)
                self.assertNotIn(NOT_UPDATED, said)

    def serve_own(self):
        self.server.serve(OWN, self.installed)

    def test_what_is_not_built_or_not_known_says_so(self):
        for given, status in ((["pair"], NOT_BUILT), (["status"], NOT_BUILT), (["walk"], 2),
                              (["run", "--backend", "nowhere"], 2)):
            with self.subTest(given):
                got, said = self.run_it(*given)
                self.assertEqual(got, status)
                self.assertIn("error: ", said)
        self.assertEqual(self.server.asked, [])

    def test_a_backend_that_differs_from_the_settings_is_refused(self):
        status, said = self.run_it("run", "--backend", "http://127.0.0.1:1")
        self.assertEqual(status, 2)
        self.assertIn(self.server.address, said)
        self.assertEqual(self.server.asked, [])

    def test_a_backend_that_is_the_settings_own_is_taken(self):
        self.serve_own()
        self.assertEqual(self.run_it("--backend", self.server.address + "/")[0], NOT_BUILT)
        self.assertEqual(self.server.asked, ["/connector/current"])

    def test_with_no_settings_the_backend_given_is_asked(self):
        self.serve_own()
        (self.home / "config.toml").unlink()
        self.assertEqual(self.run_it("--backend", self.server.address)[0], NOT_BUILT)
        self.assertEqual(self.server.asked, ["/connector/current"])
        # It writes no settings yet.
        self.assertEqual([f.name for f in self.home.iterdir()], ["run.lock"])

    def test_damaged_settings_still_let_it_update_and_then_say_so(self):
        self.serve_own()
        self.settings('token = "cut short')
        status, said = self.run_it("--backend", self.server.address)
        self.assertEqual(status, 2)
        self.assertIn("cannot be read", said)
        self.assertNotIn("cut short", said)
        self.assertEqual(self.server.asked, ["/connector/current"])

    def test_it_does_not_run_beside_the_python_connector(self):
        lock = connector_python.run_lock()(str(self.home / "run.lock"))
        self.assertTrue(lock.take())
        try:
            status, said = self.run_it()
        finally:
            lock.release()
        self.assertEqual(status, 1)
        self.assertIn(RUN_TWICE, said)
        self.assertEqual(self.server.asked, [])
        self.serve_own()
        self.assertEqual(self.run_it()[0], NOT_BUILT)

    @unittest.skipIf(os.name == "nt" or os.geteuid() == 0, "folder modes hold no one here")
    def test_a_settings_folder_that_cannot_be_written_is_told_from_a_second_run(self):
        self.home.chmod(0o500)
        self.addCleanup(self.home.chmod, 0o700)
        status, said = self.run_it()
        self.assertEqual(status, 1)
        self.assertIn("cannot be made or written to", said)
        self.assertNotIn(RUN_TWICE, said)


class Wire(ProgramCase):
    def exchange(self, *lines, faults=()):
        test_build = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / ("connector-test-build" + EXE)
        text = "".join((line if isinstance(line, str) else json.dumps(line)) + "\n"
                       for line in lines)
        done = subprocess.run([str(test_build), *faults], input=text, capture_output=True, text=True,
                              encoding="utf-8", timeout=HANG_GUARD_S)
        return done.returncode, [json.loads(line) for line in done.stdout.splitlines()], \
            done.stderr

    def do(self, command, n, now=1000.0, **more):
        return {"do": command, "n": n, "now": now, "wall": 1766500000.0 + now, **more}

    def open(self, n=1, **more):
        return self.do("open", n, **{"wire": 1, "home": str(self.home), "code": "ABCD2345",
                                     "new_codes": [], "rand": [0.5], "seconds": {},
                                     "additions": "at_once", "points": [], **more})

    HELLO = {"tell": "hello", "wire": 1, "connector": "rust"}

    def test_open_tick_and_close(self):
        status, said, errors = self.exchange(
            self.open(later="ignored"), self.do("tick", 2, 1001.0),
            {"answer": 1, "now": 1001.0, "wall": 1766501001.0, "status": 200,
             "headers": {"Content-Type": "application/json"}, "chunks": ["e30="]},
            self.do("addition", 3, 1001.0), self.do("close", 4, 1002.0))
        self.assertEqual((status, errors), (0, ""))
        asked = said.pop(2)
        self.assertEqual((asked["ask"], asked["n"], asked["path"]),
                         ("http", 1, "/printer/connector/sync"))
        answers = [message for message in said if message.get("tell") != "line"]
        self.assertEqual(answers, [self.HELLO, {"done": 1}, {"done": 2}, {"done": 3, "ran": False},
                                   {"done": 4}])

    def test_a_planted_fault_that_is_not_known_ends_it(self):
        status, said, errors = self.exchange(self.open(), faults=("skip-the-note", "nonsense"))
        self.assertEqual((status, said), (70, []))
        self.assertIn("nonsense", errors)

    def test_a_mistake_ends_the_process_at_once(self):
        for lines in ([self.do("jump", 1)], [self.do("tick", 1)], [self.open(wire=2)],
                      [self.open(), self.open(2)], [self.open(), self.do("tick", 3)],
                      [self.open(), self.do("tick", 2, 999.0)], [{"answer": 1, "now": 1, "wall": 1}],
                      [self.open(), self.do("tick", 2, events=[{"printer": "A", "connected": True}])],
                      ["not JSON"], [self.open()], [{"do": "open", "n": 1}]):
            with self.subTest(lines=lines):
                status, said, errors = self.exchange(*lines)
                self.assertEqual(status, 70)
                self.assertEqual(said[0], self.HELLO)
                self.assertTrue(errors.startswith("the wire: "))

    def test_open_takes_the_lock_that_the_python_connector_then_misses(self):
        """The reverse of the lock's other test: held by Rust, refused to Python."""
        test_build = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / ("connector-test-build" + EXE)
        lock = connector_python.run_lock()(str(self.home / "run.lock"))
        with subprocess.Popen([str(test_build)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8") as process:
            try:
                process.stdin.write(json.dumps(self.open()) + "\n")
                process.stdin.flush()
                self.assertEqual(json.loads(process.stdout.readline()), self.HELLO)
                self.assertEqual(json.loads(process.stdout.readline()), {"done": 1})
                self.assertFalse(lock.take())
                status, said, _ = self.exchange(self.open())
                self.assertEqual(status, 1)
                self.assertIn(RUN_TWICE, said[1]["text"])
            finally:
                process.kill()
        # The system let it go with the process.
        self.assertTrue(lock.take())
        lock.release()


if __name__ == "__main__":
    unittest.main()
