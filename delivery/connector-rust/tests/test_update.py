"""The update at the start of `run`, on real programs and a PenguinSlicer on loopback. The
renames that fail are in src/swap.rs, where they can be made to."""

import json
import os
import threading
import unittest

from programs import (BUILT, DOWNLOAD, EXE, LATER, MAC, NAME, NOT_UPDATED, OTHER, OWN, RUN_TWICE, RUNS, SYSTEM, THIRD,
                      WINDOWS, ProgramCase, connector, stand_in)

CURRENT = "/connector/current"
#: Short waits for a server that stays silent.
SHORT = ("--update-silence-seconds", "0.1")


class Update(ProgramCase):
    def test_the_connector_version_that_runs_is_not_downloaded_again(self):
        self.server.serve(OWN, self.installed)
        _, said = self.run_it()
        self.assertEqual(self.server.asked, [CURRENT])
        self.assertNotIn(NOT_UPDATED, said)

    def test_a_new_one_takes_the_place_and_runs(self):
        self.serve(OTHER, connector(OTHER))
        status, said = self.run_it()
        self.assertEqual(status, 0)
        self.assertEqual(said.count(RUNS), 1)
        self.assertEqual(self.program.read_bytes(), self.server.program)
        self.assertEqual(self.run_it("version")[1].split()[2], OTHER)
        # The old one goes when the new one starts; on Windows, where it still runs, at the next.
        self.assertEqual(len(self.files()), 2 if WINDOWS else 1)
        self.run_it()
        self.assertEqual(self.files(), [NAME])

    def test_the_new_one_gets_what_was_typed_the_window_and_the_last_word(self):
        self.serve(OTHER, stand_in())
        process = self.start("run", "--backend", self.server.address)
        process.stdout.readline()
        self.assertIn(f'stand-in {OTHER} runs, from an update: true, given: ["run", "--backend"',
                      process.stdout.readline())
        process.stdin.write("\n")
        process.stdin.flush()
        self.assertEqual(process.wait(), 7)

    def test_a_trial_shows_nothing_of_the_settings_and_writes_nothing(self):
        self.settings(f'backend_url = "{self.server.address}"\ntoken = "made-up-token"\n\n[[printers]]\n'
                      'id = "p1"\nname = "Shop"\naddress = "127.0.0.1"\nserial = "made-up-serial"\n'
                      'access_code = "made-up-code"\n')
        self.server.serve(OWN, self.installed)

        def folder():
            return {path: path.is_file() and path.read_bytes() for path in self.folder.rglob("*")}

        before = folder()
        process = self.start("version", "--trial")
        said = process.communicate()[0]
        self.assertEqual(said.splitlines()[2:], ["settings read", "PenguinSlicer answered"])
        self.assertNotIn("made-up", said)
        self.assertEqual((folder(), self.server.asked), (before, [CURRENT]))

    def test_one_without_a_good_signature_is_not_even_downloaded(self):
        """What only the whole program shows: that the start asks for the signature, and goes on without
        one. What a good one is, is in src/signed.rs."""
        self.serve(OTHER, connector(OTHER))
        self.server.key = "another"
        _, said = self.run_it()
        self.assert_kept(said, "signature in PenguinSlicer's answer is not valid")
        self.server.answers[CURRENT] = lambda request: request.answer(
            json.dumps({"code": OTHER, "built": LATER, "files": {}}).encode())
        _, said = self.run_it()
        self.assert_kept(said, "answer has no signature")
        self.assertEqual(self.server.asked, [CURRENT, CURRENT])

    def test_one_built_earlier_is_not_taken(self):
        for built in (BUILT, "2026-12-22T16:00:00Z"):
            self.serve(OTHER, connector(OTHER, built), built)
            _, said = self.run_it()
            self.assertNotIn(NOT_UPDATED, said)
            self.assertEqual(self.program.read_bytes(), self.installed)
        self.assertEqual(self.server.asked, [CURRENT, CURRENT])

    def test_a_later_program_that_knows_no_trial_is_not_taken(self):
        self.serve(OTHER, stand_in())
        _, said = self.run_it(STAND_IN="knows no trial")
        self.assert_kept(said, "did not show that it works")

    def test_a_server_that_always_names_another_costs_one_swap_and_then_it_runs(self):
        # Each question is answered with a code id that is not the asker's.
        codes = iter([OTHER, THIRD, OTHER, THIRD])

        def current(request):
            self.serve(code := next(codes), connector(code))
            request.answer(json.dumps(self.server.current()).encode())

        self.server.answers[CURRENT] = current
        status, said = self.run_it()
        self.assertEqual(status, 0)
        self.assertEqual(self.server.asked, [CURRENT, DOWNLOAD, CURRENT])
        self.assertEqual(said.count(RUNS), 1)

    def test_a_deploy_between_the_question_and_the_download_is_asked_about_once_more(self):
        self.serve(OTHER, connector(OTHER))
        turns = []

        def current(request):
            turns.append(1)
            changed = {"sha256": "0" * 64} if len(turns) == 1 else {}
            request.answer(json.dumps(self.server.current(**changed)).encode())

        self.server.answers[CURRENT] = current
        _, said = self.run_it()
        self.assertEqual(self.server.asked, [CURRENT, DOWNLOAD, CURRENT, DOWNLOAD, CURRENT])
        self.assertNotIn(NOT_UPDATED, said)
        self.assertEqual(self.program.read_bytes(), self.server.program)

    def test_a_file_that_is_never_the_one_named_is_given_up_after_the_second(self):
        self.serve(OTHER, connector(OTHER))
        size = len(self.server.program)
        for changed in ({"sha256": "0" * 64}, {"size": size - 1}, {"size": size + 1}):
            with self.subTest(changed):
                self.server.asked.clear()
                self.server.answers[CURRENT] = lambda request: request.answer(
                    json.dumps(self.server.current(**changed)).encode())
                _, said = self.run_it()
                self.assertEqual(self.server.asked, [CURRENT, DOWNLOAD, CURRENT, DOWNLOAD])
                self.assert_kept(said, "not the one PenguinSlicer named")

    def test_a_server_that_does_not_answer_as_it_should_leaves_the_connector_as_it_is(self):
        def page(request):
            request.answer(b"<!doctype html><title>Sign in</title>")

        def huge(request):
            request.answer(b"{" + b" " * 100_000 + b"}")

        def elsewhere(request):
            request.answer(b"", 302, Location=self.server.address + "/other")

        cases = [("no answer of ours", page, 1, "not of the form expected"),
                 ("too long", huge, 1, "not of the form expected"),
                 ("a redirect", elsewhere, 1, "answered 302"),
                 ("not found", lambda r: r.answer(b"no", 404), 1, "no printer connector to give"),
                 ("failing", lambda r: r.answer(b"no", 503), 2, "answered 503"),
                 ("cut off", lambda r: r.connection.close(), 2, "connection")]
        for name, answer, asked, reason in cases:
            with self.subTest(name):
                self.server.asked.clear()
                self.server.answers[CURRENT] = answer
                _, said = self.run_it()
                self.assertEqual(self.server.asked, [CURRENT] * asked)
                self.assert_kept(said, reason)

    def test_a_server_that_says_nothing(self):
        self.server.answers[CURRENT] = lambda request: self.server.let_go.wait()
        self.assert_kept(self.run_it(*SHORT)[1], "in time")

    def test_a_server_that_is_not_there(self):
        self.server.end()
        self.assert_kept(self.run_it()[1], "PenguinSlicer refused the connection")

    def test_a_download_cut_off_is_tried_once_more(self):
        self.serve(OTHER, connector(OTHER))
        whole = self.server.program
        turns = []

        def cut(request):
            turns.append(1)
            if len(turns) == 1:
                request.answer(whole[:1000], length=len(whole))
                request.close_connection = True
            else:
                request.answer(whole)

        self.server.answers[DOWNLOAD] = cut
        _, said = self.run_it()
        self.assertEqual(self.server.asked, [CURRENT, DOWNLOAD, DOWNLOAD, CURRENT])
        self.assertNotIn(NOT_UPDATED, said)
        self.assertEqual(self.program.read_bytes(), whole)

    def test_a_download_that_stops_is_given_up(self):
        self.serve(OTHER, connector(OTHER))

        def cut(request):
            request.answer(self.server.program[:1000], length=len(self.server.program))
            self.server.let_go.wait()

        self.server.answers[DOWNLOAD] = cut
        self.assert_kept(self.run_it(*SHORT)[1], "in time")

    def test_an_answer_that_never_ends_is_given_up_at_the_first_byte_too_many(self):
        self.serve(OTHER, connector(OTHER))

        def endless(request):
            request.answer(self.server.program, length=10**12)
            try:
                while not self.server.let_go.is_set():
                    request.wfile.write(b"more" * 1000)
            except OSError:
                pass

        self.server.answers[DOWNLOAD] = endless
        _, said = self.run_it()
        # Taken for a deploy that came in between, so asked about once more.
        self.assertEqual(self.server.asked, [CURRENT, DOWNLOAD, CURRENT, DOWNLOAD])
        self.assert_kept(said, "not the one PenguinSlicer named")

    def test_an_answer_that_trickles_is_given_up_when_the_updates_time_is_over(self):
        self.serve(OTHER, connector(OTHER))

        def trickle(request):
            request.answer(b"", length=len(self.server.program))
            try:
                while not self.server.let_go.wait(0.01):
                    request.wfile.write(b"x")
            except OSError:
                pass

        # How far it comes in that time is the computer's to say, and it is given up all the same.
        for path in (CURRENT, DOWNLOAD):
            with self.subTest(path):
                self.server.answers = {path: trickle}
                _, said = self.run_it("--update-whole-seconds", "0.5")
                self.assert_kept(said, "took too long")

    def script(self):
        """A file that begins as a program, which the system refuses, and which a shell would run
        as a script; where it lies; and the file that script makes."""
        made = self.folder / "made-by-a-shell"
        begins = b"\x7fELF" if SYSTEM == "linux" else b"\xcf\xfa\xed\xfe"
        data, file = begins + f"\necho ran > '{made}'\nexit 1\n".encode(), self.home / "script"
        file.write_bytes(data)
        file.chmod(0o755)
        return data, file, made

    # Two tests, one for each place a new program is started. What the guard itself does is
    # tested in src/swap.rs.
    @unittest.skipIf(WINDOWS, "no shell is ever given a program to start there")
    def test_no_shell_runs_a_refused_file_at_the_trial(self):
        data, file, made = self.script()
        if MAC:
            # Rust's usual way of starting a program there hands the file to a shell: were the
            # guard not used at the trial, this test would fail. On Linux that way never does.
            quiet = [(os.POSIX_SPAWN_OPEN, 2, os.devnull, os.O_WRONLY, 0)]
            os.waitpid(os.posix_spawnp(str(file), [str(file)], os.environ, file_actions=quiet), 0)
            self.assertTrue(made.exists())
            made.unlink()
        self.server.serve(OTHER, data)
        _, said = self.run_it()
        self.assertFalse(made.exists())
        self.assert_kept(said, "did not start the new one")

    @unittest.skipIf(WINDOWS, "no shell is ever given a program to start there")
    def test_no_shell_runs_a_refused_file_at_the_real_start(self):
        _, file, made = self.script()
        self.serve(OTHER, stand_in())
        _, said = self.run_it(STAND_IN="spoils itself", SPOILED_WITH=str(file))
        self.assertFalse(made.exists())
        self.assert_kept(said, "the new one did not start")

    def test_a_program_that_is_not_what_it_should_be_never_takes_the_place(self):
        limit = ("--update-first-start-seconds", "0.2")
        cases = [("is another", stand_in(), (), "not the one PenguinSlicer named"),
                 ("another code id", stand_in(THIRD), (), "not the one PenguinSlicer named"),
                 ("ends with an error", stand_in(), (), "stopped with an error"),
                 ("says nothing", stand_in(), limit, "did not say what it is in time"),
                 ("no program", b"#!/bin/sh\necho no\n", (), "not the one PenguinSlicer named"),
                 ("does not start", self.installed[:4] + b"\0" * 5000, (), "did not start the new one")]
        for name, data, given, reason in cases:
            with self.subTest(name):
                data = data if name in ("no program", "does not start") else self.signed(data)
                self.server.serve(OTHER, data)
                _, said = self.run_it(*given, STAND_IN=name)
                self.assert_kept(said, reason)

    @unittest.skipIf(WINDOWS or os.geteuid() == 0, "folder modes hold no one here")
    def test_a_folder_that_cannot_be_written_to_keeps_a_working_connector(self):
        self.serve(OTHER, connector(OTHER))
        self.folder.chmod(0o500)
        try:
            _, said = self.run_it()
        finally:
            self.folder.chmod(0o700)
        self.assertEqual(self.server.asked, [CURRENT])
        self.assert_kept(said, "cannot be written to")

    def test_two_starts_at_once_give_one_update_and_one_already_running(self):
        self.serve(OTHER, stand_in())
        asked, go_on = threading.Event(), threading.Event()

        def file(request):
            asked.set()
            go_on.wait()
            request.answer(self.server.program)

        self.addCleanup(go_on.set)
        self.server.answers[DOWNLOAD] = file
        first = self.start()
        asked.wait()
        status, said = self.run_it()
        self.assertEqual(status, 1)
        self.assertIn(RUN_TWICE, said)
        # It removed nothing of the update under way.
        self.assertEqual(len(self.files()), 2)
        go_on.set()
        first.stdout.readline()
        self.assertIn("from an update: true", first.stdout.readline())
        self.assertEqual(self.server.asked, [CURRENT, DOWNLOAD, CURRENT])

    def test_leftovers_go_at_the_next_start_and_nothing_else_does(self):
        self.server.serve(OWN, self.installed)
        stem = NAME.removesuffix(EXE)
        for name in (f"{stem}.new-0123456789abcdef{EXE}", f"{stem}.old-0123456789abcdef{EXE}",
                     f"{stem}.old-notes.txt", "connector.py"):
            (self.folder / name).write_text("left")
        self.run_it()
        self.assertEqual(self.files(), sorted([NAME, f"{stem}.old-notes.txt", "connector.py"]))

    def test_ctrl_c_during_an_update_stops_it_and_the_connector_is_still_there(self):
        self.serve(OTHER, connector(OTHER))
        asked = threading.Event()

        def file(request):
            request.answer(self.server.program[:1000], length=len(self.server.program))
            asked.set()
            self.server.let_go.wait()

        self.server.answers[DOWNLOAD] = file
        process = self.start()
        asked.wait()
        self.interrupt(process)
        self.assertEqual(process.wait(), 130)
        self.assertIn("is stopping", process.stdout.read())
        self.assertEqual(self.program.read_bytes(), self.installed)
        self.server.answers.clear()
        self.server.serve(OWN, self.installed)
        self.run_it()
        self.assertEqual(self.files(), [NAME])

    @unittest.skipUnless(WINDOWS, "elsewhere the new program takes the old one's place")
    def test_ctrl_c_while_the_old_program_waits_is_the_new_ones_alone(self):
        self.serve(OTHER, stand_in())
        process = self.start()
        process.stdout.readline()
        process.stdout.readline()
        self.interrupt(process)
        process.stdin.write("\n")
        process.stdin.flush()
        self.assertEqual(process.wait(), 7)


if __name__ == "__main__":
    unittest.main()
