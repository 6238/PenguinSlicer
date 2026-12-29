"""The connection to a Prusa (src/connections/prusalink.rs) against the simulated PrusaLink, over loopback
HTTP: that the two sign alike, and what each answer becomes. How a state is read is held by the modules'
own tests, on the file of answers that the simulated PrusaLink gives."""

import socket
import unittest

import test_connections as connections
from programs import NEVER_S

from simulator import prusalink  # noqa: E402 (test_connections puts its folder on the path)

USER, PASSWORD, SERIAL = "maker", connections.CODE, "CZPX4720X004XC34242"
#: Neither the username nor the password.
WRONG = "another"
NAME = "part-j01234567.gcode"
GCODE = b"G1 X1 Y1\n" * 20_000
AT_ONCE = {"look_s": 0.002, "look_printing_s": 0.002, "reconnect_second_s": 0.001}


class PrusaCase(connections.ConnectionsCase):
    def link(self, scenario="whole_print", **more):
        link = prusalink.SimulatedPrusaLink(scenario, username=USER, password=PASSWORD, **more)
        self.addCleanup(link.stop)
        return link.start()

    def built_in(self, **more):
        link = prusalink.BuiltInPrusaLink(password=PASSWORD, **more)
        self.addCleanup(link.stop)
        return link.start()

    def program(self, **waits):
        return super().program(prusa=True, **{**AT_ONCE, **waits})

    def place(self, link, **changed):
        return {"mqtt": link.port, "username": USER, "access_code": PASSWORD, "serial": SERIAL, **changed}

    def connected(self, link, **waits):
        program = self.program(**waits)
        program.do("connect", **self.place(link))
        program.until("connected")
        return program

    def until_state(self, program, state):
        """The first answer about that state, and every message before it."""
        before = []
        while True:
            said = program.until("message")[0]["message"]["prusalink"]
            before.append(said)
            if said["path"] == "/api/v1/status" and said["status"] == 200 \
                    and said["body"]["printer"]["state"] == state:
                return said["body"], before


class SigningIn(PrusaCase):
    def test_every_request_is_signed_and_one_that_ran_out_is_signed_again(self):
        link = self.link()
        program = self.connected(link)
        self.until_state(program, "IDLE")
        self.assertEqual([one[2] for one in link.asked].count(401), 1, link.asked)
        link.stale()
        link.wait_for(lambda: [one[2] for one in link.asked].count(401) == 2)
        self.until_state(program, "IDLE")
        self.assertNotIn("lost", [event["event"] for event in list(program.events.queue)])

    def test_refused_credentials_are_tried_ever_later_until_they_are_right(self):
        link = self.link()
        link.password = WRONG
        program = self.program()
        program.do("connect", **self.place(link))
        for wait in (1, 2, 4):
            failed, _ = program.until("failed")
            self.assertEqual(failed, {
                "event": "failed", "reason": "access_code", "next_try_s": wait,
                "detail": "PrusaLink refused the username and the password"})
        link.password = PASSWORD
        program.until("connected")
        link.password = WRONG
        program.until("lost")
        self.assertEqual(program.until("failed")[0]["next_try_s"], 2)

    def test_what_is_there_decides_whether_it_can_be_added(self):
        refused = socket.create_server(("127.0.0.1", 0))
        nobody = refused.getsockname()[1]
        refused.close()
        for planted, found in (
                ({}, ["applied", SERIAL]),
                ({"password": WRONG}, ["rejected", ""]),
                ({"username": WRONG}, ["rejected", ""]),
                ({"not_prusalink": True}, ["not_prusalink", ""]),
                ({"original": "PrusaLink I3MK3"}, ["other_model", ""]),
                ({"serial": ""}, ["printer_not_told", ""]),
                ({"starting": True}, ["printer_not_told", ""]),
                ({"takes_files": False}, ["prusalink_too_old", ""]),
                ({"silent": True}, ["address_silent", ""]),
                (None, ["address_silent", ""])):
            with self.subTest(planted):
                link = self.link()
                for name, value in (planted or {}).items():
                    setattr(link, name, value)
                # Only one that is silent uses its limit up.
                program = self.program(answer_s=0.05 if planted == {"silent": True} else NEVER_S)
                port = nobody if planted is None else link.port
                checked = program.do("check_addition", **self.place(link, mqtt=port, serial=""))
                self.assertEqual(checked[:2], found)
                # Why there was no answer as PrusaLink's, for the log.
                self.assertEqual(bool(checked[3]), found[0] in (
                    "rejected", "not_prusalink", "address_silent"))
                link.stop()

    def test_a_later_prusa_is_added_when_a_person_chose_its_model(self):
        link = self.built_in(model="CORE One L")
        program, place = self.program(), self.place(link, serial="")
        self.assertEqual(program.do("check_addition", **place), ["other_model", "", "8.1.0", ""])
        for tells, stated in ((True, "8.1.0"), (False, None)):
            link.tells_model = tells
            self.assertEqual(program.do("check_addition", any_model=True, **place),
                             ["applied", SERIAL, stated, ""])

    def test_another_printers_prusalink_is_said_to_be_another(self):
        link = self.link(serial="CZPX4720X004XC99999")
        program = self.program(reconnect_second_s=NEVER_S)
        program.do("connect", **self.place(link))
        failed, before = program.until("failed")
        self.assertEqual((failed["reason"], before[-1]["event"], before[-1]["serial_end"]),
                         ("other", "other_serial", "9999"))


class Printing(PrusaCase):
    def upload(self, program, data=GCODE, **more):
        return program.do("upload", file=self.file(data), name=NAME, **more)

    def test_a_file_is_sent_started_once_it_is_found_followed_and_removed(self):
        # Half a second passes with each start that is asked for.
        link = self.link()
        link.clock = lambda: 100 + 0.5 * sum(method == "POST" for method, *_ in link.asked)
        program = self.connected(link)
        uploaded = self.upload(program)
        self.assertEqual((uploaded["note"], uploaded["failed"], uploaded["sent"]),
                         (f"PrusaLink took the whole file, {len(GCODE)} bytes", None, len(GCODE)))
        self.assertEqual(link.files, {NAME: GCODE})
        self.assertEqual(program.do("send", kind="start", name=NAME), ["answered", True, 204, ""])
        self.assertEqual([status for method, _, status in link.asked if method == "POST"], [404, 404, 204])
        status, before = self.until_state(program, "PRINTING")
        self.assertEqual(status["job"]["id"], 17)
        # The job, with the name of its file, is heard before its first state.
        self.assertEqual((before[-2]["path"], before[-2]["body"]["file"]["name"]), ("/api/v1/job", NAME))
        link.step(), link.step(), link.step()
        status, _ = self.until_state(program, "FINISHED")
        self.assertNotIn("job", status)
        link.clock = lambda: 1000.0
        self.until_state(program, "IDLE")
        self.assertEqual(program.do("delete", name=NAME), ["Removed", "204"])
        self.assertEqual(program.do("delete", name=NAME)[0], "NotOnPrinter")

    def test_a_job_is_asked_for_only_when_it_is_a_new_one(self):
        link = self.link()
        program = self.connected(link)
        link.start_at_printer("one.gcode")
        self.until_state(program, "PRINTING")
        for _ in range(3):
            self.until_state(program, "PRINTING")
        link.set_state("idle")
        self.until_state(program, "IDLE")
        link.start_at_printer("two.gcode")
        self.until_state(program, "PRINTING")
        self.assertEqual(sum(path == prusalink.JOB for _, path, _ in link.asked), 2)

    def test_the_job_that_prints_is_stopped_and_each_no_is_told(self):
        link = self.link()
        program = self.connected(link)
        self.until_state(program, "IDLE")
        self.assertEqual(program.do("send", kind="stop", sequence=1), ["no"])
        link.start_at_printer(NAME)
        link.set_state("attention_in_a_print")
        self.until_state(program, "ATTENTION")
        self.assertEqual(program.do("send", kind="stop", sequence=1), [
            "answered", False, 409, "Operation you want can only be done when printer is printing."])
        link.set_state("printing")
        self.assertEqual(program.do("send", kind="stop", sequence=1), ["answered", True, 204, ""])
        self.assertEqual(link.stopped, [17])
        self.until_state(program, "STOPPED")

    def test_a_start_that_is_refused_and_one_in_doubt(self):
        link = self.link()
        program = self.connected(link)
        self.upload(program)
        link.answer_next("POST", "start_refused")
        self.assertEqual(program.do("send", kind="start", name=NAME),
                         ["answered", False, 409, "Printer is not in state to print."])
        link.answer_next("POST", "fault")
        said = program.do("send", kind="start", name=NAME)
        self.assertEqual((said[0], said[1].split(":")[0]), ("may_have_left", "PrusaLink answered 500"))
        self.assertEqual(link.started, [])
        # A file it never finds is given up after ten tries.
        link.files.clear()
        self.assertEqual(program.do("send", kind="start", name=NAME)[:3], ["answered", False, 404])
        self.assertEqual(sum(method == "POST" for method, *_ in link.asked), 12)

    def test_an_upload_that_fails_says_why(self):
        link = self.link()
        program = self.connected(link)
        for planted, failed, detail in (
                ("upload_file_there", "File already exists.", "409: File already exists."),
                ("upload_failed", "File upload has failed", "400: File upload has failed"),
                ("fault", None, "answered 500")):
            with self.subTest(planted):
                link.answer_next("PUT", planted)
                uploaded = self.upload(program)
                self.assertIn(detail, uploaded["detail"])
                self.assertEqual(uploaded["failed"], failed or uploaded["failed"])
        link.cut_upload_at = 50_000
        self.assertTrue(self.upload(program)["failed"])
        uploaded = self.upload(program, cancel_at=65_536)
        self.assertEqual((uploaded["failed"], link.files), ("cancelled", {}))

    def test_a_file_whose_last_block_would_be_one_byte_is_sent_with_an_empty_line_more(self):
        link = self.link()
        data = b";" * prusalink.BLOCK + b"\n"
        uploaded = self.upload(self.connected(link), data)
        self.assertEqual((uploaded["failed"], uploaded["sent"], link.files), (None, len(data), {
            NAME: data + b"\n"}))

    def test_a_prusalink_without_its_printer_stays_connected(self):
        link = self.link()
        program = self.connected(link)
        link.start_at_printer(NAME)
        self.until_state(program, "PRINTING")
        link.unplug()
        status, _ = self.until_state(program, "ERROR")
        self.assertFalse(status["printer"]["status_printer"]["ok"])
        link.starting = True
        while program.until("message")[0]["message"]["prusalink"]["status"] != 503:
            pass
        link.starting = False
        link.plug()
        self.until_state(program, "IDLE")
        self.assertNotIn("lost", [event["event"] for event in list(program.events.queue)])

    def test_a_silent_prusalink_is_lost_and_found_again(self):
        link = self.link()
        program = self.connected(link, answer_s=0.05)
        link.silent = True
        self.assertIn("did not answer", program.until("lost")[0]["detail"])
        with link._changed:
            link.silent = False
            link._changed.notify_all()
        self.until_state(program, "IDLE")


class TheBuiltInOne(PrusaCase):
    """What differs with the PrusaLink in a printer's own firmware."""

    def test_a_file_goes_to_the_usb_drive_and_its_print_is_followed_and_stopped(self):
        link = self.built_in()
        program = self.connected(link)
        self.assertIsNone(program.do("upload", file=self.file(GCODE), name=NAME)["failed"])
        self.assertEqual(link.files, {NAME: GCODE})
        self.assertEqual(program.do("send", kind="start", name=NAME), ["answered", True, 204, ""])
        _, before = self.until_state(program, "PRINTING")
        [job] = [said for said in before if said["path"] == prusalink.JOB]
        self.assertEqual(job["body"]["file"]["display_name"], NAME)
        link.set_state("attention_in_a_print")
        self.until_state(program, "ATTENTION")
        self.assertEqual(program.do("send", kind="stop", sequence=1), ["answered", True, 204, ""])
        self.until_state(program, "STOPPED")
        # It shows that until someone leaves the screen, and takes the next print all the same.
        self.assertEqual(program.do("send", kind="start", name=NAME)[1:3], [True, 204])
        self.assertEqual([one[2] for one in link.asked].count(401), 2, "one for the file's own challenge")

    def test_a_printer_without_a_usb_drive_says_so_and_is_asked_for_its_storage(self):
        link = self.built_in()
        link.drive = False
        program = self.connected(link)
        uploaded = program.do("upload", file=self.file(GCODE), name=NAME)
        self.assertEqual(uploaded["failed"], "Failed to create file")
        self.assertIn("answered 507: Failed to create file", uploaded["detail"])
        said = []
        while not said or said[-1]["path"] != "/api/v1/storage":
            said.append(program.until("message")[0]["message"]["prusalink"])
        self.assertIs(said[-1]["body"]["storage_list"][0]["available"], False)
        [sent] = [one for one in said if one["method"] == "PUT"]
        self.assertEqual((sent["status"], sent["upload"]["bytes"], sent["upload"]["broke"]),
                         (507, len(GCODE), None))

    def test_an_upload_that_breaks_is_told_with_how_far_it_came(self):
        link = self.built_in()
        program = self.connected(link)
        link.cut_upload_at = 50_000
        self.assertTrue(program.do("upload", file=self.file(GCODE), name=NAME)["failed"])
        while (said := program.until("message")[0]["message"]["prusalink"])["method"] != "PUT":
            pass
        self.assertIsNone(said["status"])
        self.assertTrue(said["upload"]["broke"])
        self.assertGreater(said["upload"]["bytes_sent"], 0)


if __name__ == "__main__":
    unittest.main()
