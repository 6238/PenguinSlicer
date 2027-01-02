"""The program run whole: what it says it is, its commands, the settings' address, the lock of
a settings folder, and the test build's end of the wire."""

import json
import os
import subprocess
import unittest
from contextlib import contextmanager
from pathlib import Path

from programs import EXE, NOT_UPDATED, OWN, RUN_TWICE, RUNS, ProgramCase

try:
    import fcntl
except ImportError:
    import msvcrt


@contextmanager
def another_holds(path):
    """The lock as another program has it, by the system's own call; OSError when it is held."""
    with open(path, "a+b") as file:
        if os.name == "nt":
            file.seek(0)
            msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            if os.name == "nt":
                file.seek(0)
                msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)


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
                self.assertEqual(status, 0)
                self.assertIn(RUNS, said)
                self.assertNotIn(NOT_UPDATED, said)

    def serve_own(self):
        self.server.serve(OWN, self.installed)

    def test_what_is_not_known_says_so(self):
        for given in (["walk"], ["run", "--backend", "nowhere"], ["pair", "--tick-seconds", "0"]):
            with self.subTest(given):
                status, said = self.run_it(*given)
                self.assertEqual(status, 2)
                self.assertIn("error: ", said)
        self.assertEqual(self.server.asked, [])

    def test_a_backend_that_differs_from_the_settings_is_refused(self):
        status, said = self.run_it("run", "--backend", "http://127.0.0.1:1")
        self.assertEqual(status, 2)
        self.assertIn(self.server.address, said)
        self.assertEqual(self.server.asked, [])

    def test_a_backend_that_is_the_settings_own_is_taken(self):
        self.serve_own()
        self.assertEqual(self.run_it("--backend", self.server.address + "/")[0], 0)
        self.assertEqual(self.server.asked, ["/connector/current"])

    def test_with_no_settings_the_backend_given_is_asked_and_kept(self):
        self.serve_own()
        (self.home / "config.toml").unlink()
        self.assertEqual(self.run_it("--backend", self.server.address)[0], 0)
        self.assertEqual(self.server.asked, ["/connector/current"])
        # The next start needs no address, and shows the same code.
        status, said = self.run_it()
        self.assertEqual(status, 0)
        self.assertIn(self.server.address, said)
        self.assertEqual(self.server.asked, ["/connector/current"] * 2)

    def test_with_damaged_settings_it_updates_and_waits_for_pair_to_write_new_ones(self):
        self.serve_own()
        self.settings('token = "cut short')
        process = self.start("--backend", self.server.address, "--settings-look-seconds", "0.02")
        said = self.read_until(process, "cannot read it")
        self.assertNotIn("cut short", said)
        self.assertEqual(self.server.asked, ["/connector/current"])
        status, shown = self.run_it("pair", "--backend", self.server.address)
        self.assertEqual(status, 0, shown)
        self.assertIn(RUNS, self.read_until(process, RUNS))
        # It holds the settings folder again.
        status, said = self.run_it("pair")
        self.assertEqual(status, 1)
        self.assertIn("running in another window", said)
        self.interrupt(process)
        self.assertEqual(process.wait(), 0)

    def test_status_beside_a_run_says_what_is_held_and_sends_no_token(self):
        self.serve_own()
        process = self.start()
        self.read_until(process, RUNS)
        status, said = self.run_it("status")
        self.assertEqual(status, 0)
        for words in (f"PenguinSlicer's address: {self.server.address}", "token: set",
                      "printer: none yet", "PenguinSlicer: "):
            self.assertIn(words, said)
        self.assertNotIn("made-up", said)

    def test_it_does_not_run_while_another_program_holds_the_lock(self):
        with another_holds(self.home / "run.lock"):
            status, said = self.run_it()
        self.assertEqual(status, 1)
        self.assertIn(RUN_TWICE, said)
        self.assertEqual(self.server.asked, [])
        self.serve_own()
        self.assertEqual(self.run_it()[0], 0)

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
                              encoding="utf-8")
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

    def test_open_takes_the_lock_that_another_program_then_misses(self):
        """The reverse of the lock's other test."""
        test_build = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / ("connector-test-build" + EXE)
        with subprocess.Popen([str(test_build)], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              text=True, encoding="utf-8") as process:
            try:
                process.stdin.write(json.dumps(self.open()) + "\n")
                process.stdin.flush()
                self.assertEqual(json.loads(process.stdout.readline()), self.HELLO)
                self.assertEqual(json.loads(process.stdout.readline()), {"done": 1})
                with self.assertRaises(OSError), another_holds(self.home / "run.lock"):
                    pass
                status, said, _ = self.exchange(self.open())
                self.assertEqual(status, 1)
                self.assertIn(RUN_TWICE, said[1]["text"])
            finally:
                process.kill()
        # The system let it go with the process.
        with another_holds(self.home / "run.lock"):
            pass


if __name__ == "__main__":
    unittest.main()
