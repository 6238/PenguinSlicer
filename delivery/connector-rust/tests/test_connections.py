"""The printer's connections (src/connections/, src/camera_reader.rs, src/connection_check.rs)
against the simulated printer and camera, and against devices scripted to misbehave, all on
loopback. The Rust tests hold what needs no other end: these show that the connector and
another TLS, MQTT, FTP and RTSP agree, and what is left of a command when a connection fails.

The Rust side is tests/programs/connections.rs, driven by a line for each command."""

import base64
import contextlib
import itertools
import json
import os
import queue
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from programs import EXE, NEVER_S

DELIVERY = Path(__file__).resolve().parents[2]
if str(DELIVERY) not in sys.path:
    sys.path.insert(0, str(DELIVERY))

from simulator import camera as simulated_camera  # noqa: E402
from simulator import printer as simulated  # noqa: E402

SERIAL, OTHER_SERIAL, CODE = "0930SIM00000001", "0930SIM00000002", "73915820"
VALUES = json.loads((DELIVERY / "connector/tests/fixtures/printer-values.json").read_text(
    encoding="utf-8"))
#: Several blocks, and an end that fills none.
CONTENT = bytes(range(256)) * 400 + b"end"
PICTURE = b"".join(b"\0\0\0\1" + unit for unit in (
    simulated_camera.SPS, simulated_camera.PPS, *simulated_camera.SLICES))
CONNACK, SUBACK = b"\x20\x02\x00\x00", b"\x90\x03\x00\x01\x00"


def openssl(*given):
    subprocess.run(["openssl", *given], check=True, capture_output=True)


class Certificates:
    """One key and certificate for each serial number, made once a run: making them takes
    longer than all the rest."""

    def __init__(self):
        self.kept, self.make = {}, simulated._make_certificate

    def __call__(self, folder, serial):
        if serial not in self.kept:
            with tempfile.TemporaryDirectory(prefix="certificate-") as own:
                self.kept[serial] = [Path(file).read_bytes() for file in self.make(own, serial)]
        files = [Path(folder) / name for name in ("cert.pem", "key.pem")]
        for file, data in zip(files, self.kept[serial]):
            file.write_bytes(data)
        return [str(file) for file in files]


CERTIFICATES = Certificates()


class Device:
    """A device on loopback that does what a test scripts: `script(connection, number)` for
    each connection made to it, `number` counting from 0."""

    def __init__(self, case, script, *, serial=SERIAL, files=None, version=None):
        self.script, self.failed = script, []
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        with tempfile.TemporaryDirectory(prefix="device-") as folder:
            context.load_cert_chain(*(files or CERTIFICATES(folder, serial)))
        if version:
            context.minimum_version = context.maximum_version = version
        self.context, self.open = context, []
        self.listener = socket.create_server(("127.0.0.1", 0))
        self.port = self.listener.getsockname()[1]
        self.ended = threading.Semaphore(0)
        threading.Thread(target=self.accept, daemon=True).start()
        case.addCleanup(self.end)

    def accept(self):
        for number in itertools.count():
            try:
                raw, _ = self.listener.accept()
            except OSError:
                return
            self.open.append(raw)
            threading.Thread(target=self.serve, args=(raw, number), daemon=True).start()

    def serve(self, raw, number):
        try:
            with self.context.wrap_socket(raw, server_side=True) as connection:
                self.script(connection, number)
        except (OSError, ConnectionError):
            pass
        finally:
            raw.close()
            self.ended.release()

    def end(self):
        with contextlib.suppress(OSError):
            self.listener.shutdown(socket.SHUT_RDWR)
        self.listener.close()
        for raw in self.open:
            raw.close()


def log_in(connection):
    """The printer's side of a login and a subscription."""
    assert simulated._read_packet(connection)[0] == 1
    connection.sendall(CONNACK)
    assert simulated._read_packet(connection)[0] == 8
    connection.sendall(SUBACK)


def published(message, topic=f"device/{SERIAL}/report"):
    return simulated._packet(3, 0, simulated._encode_string(topic) + message)


class Program:
    def __init__(self, case, **waits):
        path = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / ("connections-program" + EXE)
        self.process = subprocess.Popen([str(path), json.dumps(waits)], stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                        encoding="utf-8")
        self.numbers, self.answers, self.arrived = itertools.count(1), {}, threading.Condition()
        self.events, self.lines, self.errors = queue.Queue(), [], []
        self.readers = [threading.Thread(target=self.read, daemon=True),
                        threading.Thread(target=self.read_errors, daemon=True)]
        for reader in self.readers:
            reader.start()
        case.addCleanup(self.end, case)

    def read(self):
        for line in self.process.stdout:
            self.lines.append(line)
            said = json.loads(line)
            if "id" not in said:
                self.events.put(said)
                continue
            with self.arrived:
                self.answers[said["id"]] = said["answer"]
                self.arrived.notify_all()

    def read_errors(self):
        self.errors.extend(self.process.stderr)

    def end(self, case):
        self.process.stdin.close()
        self.process.wait()
        for reader in self.readers:
            reader.join()
        self.process.stdout.close()
        self.process.stderr.close()
        # A thread's fault goes there, and the access code is said nowhere.
        case.assertEqual(self.errors, [])
        case.assertNotIn(CODE, "".join(self.lines))

    def begin(self, does, **given):
        number = next(self.numbers)
        self.process.stdin.write(json.dumps({"id": number, "do": does, **given}) + "\n")
        self.process.stdin.flush()
        return number

    def answer(self, number):
        with self.arrived:
            self.arrived.wait_for(lambda: number in self.answers)
            return self.answers[number]

    def do(self, does, **given):
        return self.answer(self.begin(does, **given))

    def until(self, event):
        """The next event of that name, and the ones before it."""
        before = []
        while True:
            heard = self.events.get()
            if heard["event"] == event:
                return heard, before
            before.append(heard)


class ConnectionsCase(unittest.TestCase):
    def setUp(self):
        for module in (simulated, simulated_camera):
            patched = mock.patch.object(module, "_make_certificate", CERTIFICATES)
            patched.start()
            self.addCleanup(patched.stop)

    def program(self, **waits):
        return Program(self, **waits)

    def printer(self, scenario="whole_print", changes=None, **settings):
        scenario = {**simulated.load_scenario(scenario), **(changes or {})}
        printer = simulated.SimulatedPrinter(scenario, serial=SERIAL, access_code=CODE, **settings)
        self.addCleanup(printer.stop)
        return printer.start()

    def device(self, script, **settings):
        return Device(self, script, **settings)

    def place(self, printer=None, *, mqtt=None, ftps=None, **changed):
        if printer is not None:
            mqtt, ftps = printer.mqtt_port, printer.ftps_port
        return {"mqtt": mqtt, "ftps": ftps, "serial": SERIAL, "access_code": CODE, **changed}

    def file(self, content=CONTENT):
        handle, path = tempfile.mkstemp(prefix="sliced-")
        self.addCleanup(os.unlink, path)
        with os.fdopen(handle, "wb") as file:
            file.write(content)
        return path


class StatusPort(ConnectionsCase):
    def test_each_message_reaches_the_printer_as_the_python_connector_sends_it(self):
        for version in ("1.2", "1.3"):
            with self.subTest(version):
                printer = self.printer(changes={"tls": version}, camera={})
                heard = []
                command = printer._command
                printer._command = lambda payload, qos=0: (
                    heard.append((json.loads(payload), qos)), command(payload, qos))
                program = self.program()
                program.do("connect", asks=True, **self.place(printer))
                connected, before = program.until("connected")
                self.assertEqual(connected["tls_version"], "TLSv" + version)
                self.assertEqual([event["event"] for event in before],
                                 ["attempting", "certificate", "secure_form"])
                self.assertEqual((before[1]["common_name"], before[2]["port"]), (SERIAL, "status"))
                program.until("message")
                numbers = {"sequence": 100000001}
                for given in ({"kind": "start", "name": "part-j0123abc.gcode.3mf"},
                              {"kind": "stop", **numbers}, {"kind": "light", **numbers},
                              {"kind": "answer", "print_error": 83902496,
                               "job_id": "123456789", **numbers}):
                    self.assertEqual(program.do("send", **given), ["left"])
                printer.wait_for(lambda: len(heard) >= 6, None)
                expected = [VALUES["messages"][name] for name in (
                    "whole_report_question", "model_question", "start", "stop", "light_on",
                    "warning_ignore")]
                # With the order of the keys, as an H2S was seen to take them.
                self.assertEqual([json.dumps(message) for message, _ in heard],
                                 [json.dumps(one["message"]) for one in expected])
                self.assertEqual([qos for _, qos in heard], [one["qos"] for one in expected])

    def test_no_event_comes_after_the_end(self):
        printer = self.printer()
        program = self.program()
        program.do("connect", **self.place(printer))
        program.until("connected")
        stop = threading.Event()

        def talk():
            while not stop.is_set():
                printer.publish({"layer_num": 1})
        talker = threading.Thread(target=talk)
        talker.start()
        try:
            program.until("message")
            number = program.begin("disconnect")
            program.answer(number)
        finally:
            stop.set()
            talker.join()
        answered = [index for index, line in enumerate(program.lines)
                    if json.loads(line).get("id") == number]
        self.assertEqual(program.do("send", kind="stop", sequence=1), ["no"])
        self.assertFalse([line for line in program.lines[answered[0]:] if '"event"' in line])

    def test_a_refused_access_code_is_tried_again_ever_later_until_it_is_right(self):
        printer = self.printer()
        printer.set_access_code("another")
        program = self.program(reconnect_second_s=0.001)
        program.do("connect", **self.place(printer))
        for wait in (1, 2, 4, 8):
            failed, _ = program.until("failed")
            self.assertEqual(failed, {
                "event": "failed", "reason": "access_code", "next_try_s": wait,
                "detail": "the printer refused the connection: Not authorized"})
        printer.set_access_code(CODE)
        program.until("connected")
        # The connection is one the simulated printer knows once it heard the subscription.
        printer.wait_for(lambda: printer.subscriptions, None)
        # A login that worked begins the waits again.
        printer.set_access_code("another")
        printer.drop_mqtt()
        program.until("lost")
        self.assertEqual(program.until("failed")[0]["next_try_s"], 2)

    def test_a_command_in_doubt_is_said_so_and_never_sent_again(self):
        stops = []

        def script(connection, number):
            log_in(connection)
            while True:
                kind, _, body = simulated._read_packet(connection)
                if kind == 3:
                    stops.append((number, body))
                    if number == 0:
                        return                          # gone before its answer
        device = self.device(script)
        program = self.program(reconnect_second_s=0.001, taken_s=0.05)
        program.do("connect", **self.place(mqtt=device.port))
        program.until("connected")
        self.assertEqual(program.do("send", kind="stop", sequence=1)[0], "may_have_left")
        program.until("connected")
        # No answer in time, the connection as it was.
        self.assertEqual(program.do("send", kind="stop", sequence=2), [
            "may_have_left", "the printer did not answer that it has the message"])
        self.assertEqual(program.do("send", kind="light", sequence=3), ["left"])
        program.do("disconnect")
        for _ in range(2):
            device.ended.acquire()
        numbers = [(number, json.loads(body[body.index(b"{"):])) for number, body in stops]
        self.assertEqual([(number, next(iter(sent.values()))["sequence_id"])
                          for number, sent in numbers], [(0, "1"), (1, "2"), (1, "3")])

    def test_a_silent_printer_is_asked_whether_it_is_there_and_then_given_up(self):
        kinds = []

        def script(connection, _number):
            # It says nothing after the login, and hears all there is however late it comes to it.
            assert simulated._read_packet(connection)[0] == 1
            connection.sendall(CONNACK)
            while True:
                kinds.append(simulated._read_packet(connection)[0])
        device = self.device(script)
        # Unread, a ticket turns the connector's end into a reset, which takes what came before it.
        device.context.num_tickets = 0
        program = self.program(keep_alive_s=0.05, reconnect_second_s=NEVER_S)
        program.do("connect", **self.place(mqtt=device.port))
        lost, _ = program.until("lost")
        self.assertEqual(lost["detail"],
                         "the connection to the printer closed: the printer went silent")
        device.ended.acquire()
        self.assertEqual(kinds, [8, 12])

    def test_messages_in_pieces_and_of_other_topics(self):
        answers = []

        def script(connection, _number):
            log_in(connection)
            # A printer's own number, which wants an answer.
            topic = simulated._encode_string(f"device/{SERIAL}/report")
            numbered = simulated._packet(3, 2, topic + b"\x00\x07" + b'{"n": 2}')
            for at in published(b'{"n": 0}', "device/x/report") + published(b'{"n": 1}') + numbered:
                connection.sendall(bytes([at]))
            answers.append(simulated._read_packet(connection))
            connection.sendall(b"\x30\xff\xff\xff\xff\xff")
            simulated._read_packet(connection)
        device = self.device(script)
        program = self.program(reconnect_second_s=NEVER_S)
        program.do("connect", **self.place(mqtt=device.port))
        lost, before = program.until("lost")
        self.assertEqual([event["message"] for event in before if event["event"] == "message"],
                         [{"n": 1}, {"n": 2}])
        self.assertEqual([(kind, bytes(body)) for kind, _, body in answers], [(4, b"\x00\x07")])
        self.assertIn("something other than MQTT", lost["detail"])

    def test_each_failure_to_connect_has_its_word(self):
        closed = socket.create_server(("127.0.0.1", 0))
        refusing = closed.getsockname()[1]
        closed.close()
        silent = self.device(lambda connection, _: connection.recv(1000) and connection.recv(1))
        turns_down = self.device(lambda connection, _: (
            simulated._read_packet(connection), connection.sendall(b"\x20\x02\x00\x03")))
        mute = socket.create_server(("127.0.0.1", 0))
        self.addCleanup(mute.close)
        for port, reason, detail in (
                (refusing, "refused", "the connection was refused"), (silent.port, "timeout", "did not answer the login"),
                (turns_down.port, "other", "Server unavailable"),
                (mute.getsockname()[1], "timeout", "timed out"),
                (self.printer("tls_fail").mqtt_port, "tls", "")):
            with self.subTest(reason=reason, detail=detail):
                short = {mute.getsockname()[1]: {"connect_s": 0.1}, silent.port: {"login_s": 0.1}}
                program = self.program(reconnect_second_s=NEVER_S, **short.get(port, {}))
                program.do("connect", **self.place(mqtt=port))
                failed, _ = program.until("failed")
                self.assertEqual(failed["reason"], reason, failed)
                self.assertIn(detail, failed["detail"])
                self.assertNotIn("127.0.0.1", failed["detail"])


class SerialCheck(ConnectionsCase):
    def test_a_device_that_is_not_the_printer_is_sent_nothing_on_any_port(self):
        for version in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
            with self.subTest(version):
                self.sent_nothing(version)

    def sent_nothing(self, version):
        received = []

        def script(connection, _number):
            try:
                received.append(connection.recv(1000))
            except OSError as error:
                received.append(error)
        other = self.device(script, serial=OTHER_SERIAL, version=version)
        # A ticket left unread turns the connector's end into a reset, which on Windows takes
        # what arrived before it from the device too, and it would show nothing.
        other.context.num_tickets = 0
        program = self.program(reconnect_second_s=NEVER_S)
        program.do("connect", **self.place(mqtt=other.port, ftps=other.port))
        told, _ = program.until("other_serial")
        self.assertEqual((told["port"], told["serial_end"]), ("status", "0002"))
        failed, _ = program.until("failed")
        self.assertEqual(failed["reason"], "tls")
        self.assertIn("another serial number, ending in 0002", failed["detail"])
        uploaded = program.do("upload", file=self.file(), name="part.3mf")
        self.assertIn("another serial number", uploaded["failed"])
        self.assertEqual(program.until("other_serial")[0]["port"], "file")
        self.assertEqual(program.do("delete", name="part.3mf")[0], "Unconfirmed")
        taken = program.do("picture", camera=other.port, serial=SERIAL, access_code=CODE)
        self.assertEqual(taken["failed"], "other_serial")
        self.assertEqual(program.do("check_addition", **self.place(mqtt=other.port)),
                         "AddressOtherSerial")
        checked = program.do("check", **self.place(mqtt=other.port, ftps=other.port))
        self.assertIn("its serial number ends in 0002", checked["said"])
        # The check first tries whether its two ports open, with no handshake.
        for _ in range(8):
            other.ended.acquire()
        # Each of the six that became secure ended with nothing in it.
        self.assertEqual(received, [b""] * 6)

    def test_a_certificate_of_any_kind_a_printer_may_have_is_read(self):
        with tempfile.TemporaryDirectory(prefix="certificates-") as folder:
            key, request, cert = (os.path.join(folder, name) for name in ("k", "r", "c"))
            for kind, options in {
                    "RSA 2048": ("rsa:2048",),
                    "EC P-256": ("ec", "-pkeyopt", "ec_paramgen_curve:prime256v1")}.items():
                openssl("req", "-new", "-nodes", "-newkey", *options, "-keyout", key, "-out",
                        request, "-subj", f"/CN={SERIAL}")
                # Of X.509 version 1, as an H2S's own was seen to be.
                openssl("x509", "-req", "-in", request, "-signkey", key, "-days", "1", "-out",
                        cert)
                for version in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_3):
                    with self.subTest(kind=kind, version=version):
                        device = self.device(lambda connection, _: connection.recv(1),
                                             files=(cert, key), version=version)
                        self.assertEqual(self.program().do("certificate", port=device.port),
                                         {"common_name": SERIAL, "key_type": kind})


class FilePort(ConnectionsCase):
    def connected(self, printer, **waits):
        program = self.program(**waits)
        program.do("connect", **self.place(printer))
        program.until("connected")
        return program

    def test_a_file_arrives_whole_and_is_removed(self):
        for version in ("1.2", "1.3"):
            with self.subTest(version):
                printer = self.printer(changes={"tls": version, "data_session": "resumed"})
                program = self.connected(printer)
                uploaded = program.do("upload", file=self.file(), name="part a.gcode.3mf")
                self.assertEqual(uploaded["note"], f"the printer has all {len(CONTENT)} bytes")
                self.assertEqual((uploaded["tls_version"], uploaded["sent"]),
                                 ("TLSv" + version, len(CONTENT)))
                self.assertIn("part a.gcode.3mf", uploaded["listing"])
                self.assertEqual([type(part) for part in uploaded["spent"]], [int] * 4)
                self.assertEqual(printer.files, {"part a.gcode.3mf": CONTENT})
                self.assertEqual(printer.data_resumed, [True, True])
                self.assertEqual(printer.said_goodbye, [True])
                self.assertEqual(program.do("delete", name="part a.gcode.3mf")[0], "Removed")
                self.assertEqual(program.do("delete", name="part a.gcode.3mf")[0], "NotOnPrinter")
                self.assertEqual(printer.files, {})

    def test_a_printer_that_leaves_the_tls_close_unanswered_is_not_waited_for(self):
        """There is no limit of time here: a wait for its answer would never end. Under TLS 1.3 its
        tickets are left unread, which turns an end too early into a reset that takes the file's end."""
        content = CONTENT * 20
        for version in ("1.2", "1.3"):
            with self.subTest(version):
                printer = self.printer(changes={"tls": version, "upload": {"close_unanswered": True}})
                program = self.connected(printer)
                uploaded = program.do("upload", file=self.file(content), name="part.3mf")
                self.assertEqual(uploaded["note"], f"the printer has all {len(content)} bytes")
                self.assertEqual(printer.files, {"part.3mf": content})

    def test_what_the_printer_lists_decides_and_not_what_it_answers(self):
        total = len(CONTENT)
        for scenario, upload, note, failed in (
                ("upload_426", None, "that is harmless", None),
                ("whole_print", {"short_by": 10}, None,
                 f"the printer has {total - 10} of {total} bytes"),
                ("whole_print", {"refuse": True}, None, "did not confirm that the file arrived"),
                ("whole_print", {"cut_bytes": 40000}, None, f"of {total} bytes")):
            with self.subTest(scenario=scenario, upload=upload):
                printer = self.printer(scenario, {"upload": upload} if upload else None)
                program = self.connected(printer)
                uploaded = program.do("upload", file=self.file(), name="part.3mf")
                self.assertIn(note or failed, uploaded["note" if note else "failed"], uploaded)
                if upload == {"refuse": True}:
                    self.assertIn("550 Could not create file.", uploaded["detail"])
                    self.assertEqual(uploaded["spent"][:3], [None] * 3)
                    self.assertIsInstance(uploaded["spent"][3], int)

    def test_a_folder_and_an_empty_file(self):
        printer = self.printer(changes={"folders": ["models"]})
        program = self.connected(printer)
        uploaded = program.do("upload", file=self.file(b""), name="part.3mf", folder="models/")
        self.assertEqual(uploaded["note"], "the printer has all 0 bytes", uploaded)
        self.assertEqual(printer.files, {"models/part.3mf": b""})
        self.assertEqual(program.do("delete", folder="models/", name="part.3mf")[0], "Removed")

    def test_a_printer_with_its_card_as_the_root_takes_a_file_there_and_says_why_it_takes_no_other(self):
        program = self.connected(self.printer("p1_changes_only_print"))
        uploaded = program.do("upload", file=self.file(), name="part a.3mf", folder="sdcard/")
        self.assertIn("the printer answered: 553 Could not create file.", uploaded["detail"])
        # A folder it has not is listed as an empty one, which shows nothing.
        self.assertEqual(program.do("delete", folder="sdcard/", name="part a-j8f3a2c1.gcode.3mf"),
                         ["Unconfirmed", "550 Delete operation failed.; its listing does not settle it"])
        uploaded = program.do("upload", file=self.file(), name="part a.3mf")
        self.assertEqual(uploaded["note"], f"the printer has all {len(CONTENT)} bytes")
        self.assertEqual(program.do("delete", name="part a.3mf")[0], "Removed")

    def test_a_removal_refused_without_saying_why_is_settled_by_the_printers_listing(self):
        name = "part a-j8f3a2c1.gcode.3mf"
        printer = self.printer("p1_changes_only_print")
        printer.files["other.3mf"] = b"kept"
        program = self.connected(printer)
        self.assertEqual(program.do("delete", name=name),
                         ["NotOnPrinter", "550 Delete operation failed.; its listing does not hold it"])
        # The file is there, and the answer names it.
        printer.files[name] = b"kept"
        printer.remove = lambda name: f"550 Could not delete /{name}"
        self.assertEqual(program.do("delete", name=name),
                         ["Unconfirmed", "550 Could not delete /[file]; its listing does not settle it"])

    def test_an_upload_is_cancelled_between_two_blocks(self):
        program = self.connected(self.printer())
        uploaded = program.do("upload", file=self.file(), name="part.3mf", cancel_at=40000)
        self.assertEqual((uploaded["failed"], uploaded["sent"]), ("cancelled", 65536))

    def test_a_refused_login_and_a_name_that_would_be_a_request(self):
        printer = self.printer("file_login_refused")
        program = self.connected(printer)
        uploaded = program.do("upload", file=self.file(), name="part.3mf")
        self.assertEqual(uploaded["failed"],
                         "the printer refused the upload: 530 Login incorrect.")
        self.assertEqual(program.do("delete", name="part.3mf"),
                         ["Unconfirmed", "no connection: 530 Login incorrect."])
        printer = self.printer()
        printer.files["b"] = b"kept"
        program = self.connected(printer)
        self.assertEqual(program.do("delete", name="a\r\nDELE b")[0], "Unconfirmed")
        self.assertEqual(printer.files, {"b": b"kept"})

    def test_a_file_port_that_goes_silent_ends_the_upload(self):
        device = self.device(lambda connection, _: connection.recv(1))
        program = self.program(file_silence_s=0.1, reconnect_second_s=NEVER_S)
        program.do("connect", **self.place(mqtt=device.port, ftps=device.port))
        uploaded = program.do("upload", file=self.file(), name="part.3mf")
        self.assertEqual(uploaded["failed"], "the printer refused the upload: timed out")

    def test_a_file_port_whose_line_has_no_end_is_not_heard_out(self):
        def endless(connection, _):
            with contextlib.suppress(OSError):
                for _ in range(1000):
                    connection.sendall(b"x" * 1024)

        device = self.device(endless)
        program = self.program(reconnect_second_s=NEVER_S)
        program.do("connect", **self.place(mqtt=device.port, ftps=device.port))
        uploaded = program.do("upload", file=self.file(), name="part.3mf")
        self.assertEqual(uploaded["failed"],
                         "the printer refused the upload: the printer sent a line with no end")

    def test_without_a_printer_nothing_is_reached(self):
        program = self.program()
        uploaded = program.do("upload", file=self.file(), name="part.3mf")
        self.assertEqual(uploaded["failed"], "not connected")


class Asked(list):
    """What a simulated camera was asked, and `at_play` done before it answers PLAY."""

    def __init__(self, at_play):
        super().__init__()
        self.at_play = at_play

    def append(self, method):
        super().append(method)
        if method == "PLAY":
            self.at_play()


class CameraPicture(ConnectionsCase):
    def camera(self, **settings):
        folder = tempfile.TemporaryDirectory(prefix="camera-")
        self.addCleanup(folder.cleanup)
        camera = simulated_camera.SimulatedCamera(
            folder.name, **{"serial": SERIAL, "access_code": CODE, **settings})
        self.addCleanup(camera.close)
        return camera

    def take(self, camera, program=None, **changed):
        return (program or self.program()).do("picture", **{
            "camera": camera.port, "serial": SERIAL, "access_code": CODE, **changed})

    def test_the_first_whole_picture_comes_by_either_login_however_it_is_sent(self):
        program = self.program()
        for settings in ({"login": "digest"}, {"login": "basic"}, {"video": "late"},
                         {"video": "slow"}, {"video": "described"}):
            with self.subTest(settings):
                camera = self.camera(**settings)
                taken = self.take(camera, program)
                self.assertEqual(base64.b64decode(taken.get("picture", "")), PICTURE, taken)
                self.assertLessEqual(set(camera.asked), {"DESCRIBE", "SETUP", "PLAY", "TEARDOWN"})

    def test_each_way_a_picture_does_not_come_has_its_word(self):
        program = self.program()
        for settings, changed, failed in (
                ({}, {"access_code": "another"}, "login_refused"),
                ({"listening": False}, {}, "camera_off"),
                ({"video": "other_format"}, {}, "unknown_format"),
                ({"video": "large"}, {}, "too_large")):
            with self.subTest(settings):
                taken = self.take(self.camera(**settings), program, **changed)
                self.assertEqual(taken["failed"], failed, taken)
                self.assertNotIn("127.0.0.1", taken["detail"])

    def test_no_whole_picture_in_time_has_its_word(self):
        program = self.program()
        for video in ("changes", "endless", "silent"):
            with self.subTest(video):
                camera = self.camera(video=video)
                # The time the picture has is over once the video is asked for, and not before.
                camera.asked = Asked(lambda: program.do("time_passes"))
                self.assertEqual(self.take(camera, program, timed=True)["failed"], "no_picture")

    def test_a_stop_ends_the_reading_and_the_secure_connection_that_does_not_come(self):
        program = self.program()
        camera, played = self.camera(video="silent"), threading.Event()
        camera.asked = Asked(played.set)
        number = program.begin("picture", camera=camera.port, serial=SERIAL, access_code=CODE)
        played.wait()
        program.do("cancel")
        self.assertEqual(program.answer(number)["failed"], "stopped")
        with socket.create_server(("127.0.0.1", 0)) as mute:
            number = program.begin("picture", camera=mute.getsockname()[1], serial=SERIAL,
                                   access_code=CODE)
            with mute.accept()[0] as connection:
                self.assertTrue(connection.recv(1))
                program.do("cancel")
                self.assertEqual(program.answer(number)["failed"], "stopped")


class Checks(ConnectionsCase):
    def test_the_connection_check_passes_and_stops_at_what_fails(self):
        program = self.program()
        names = ["ports", "system", "tls", "login", "first_message", "file_port"]
        for scenario, changed, failing, said in (
                ("whole_print", {}, None, None),
                ("listen_status_only", {}, "ports", "cannot reach the printer"),
                ("tls_fail", {}, "tls", "The secure connection to the printer failed"),
                ("whole_print", {"access_code": "another"}, "login", "refused the access code"),
                ("file_login_refused", {}, "file_port", "530 Login incorrect.")):
            with self.subTest(scenario=scenario, changed=changed):
                checked = program.do("check", **self.place(self.printer(scenario), **changed))
                outcomes = [step[1][0] for step in checked["steps"]]
                self.assertEqual([step[0] for step in checked["steps"]], names)
                self.assertEqual([name for name, outcome in zip(names, outcomes)
                                  if outcome == "failed"], [failing] if failing else [])
                self.assertIn(said or "", checked["said"] or "")

    def test_a_printer_to_be_added_is_taken_once_it_says_something(self):
        program = self.program()
        silent = self.printer(changes={"pushall": "ignore"})
        for printer, changed, found in (
                (self.printer(), {}, "Applied"),
                (self.printer(), {"access_code": "another"}, "Rejected"),
                (silent, {"limit_s": 0.1}, "NotAccepting"),
                (self.printer("listen_files_only"), {}, "AddressSilent")):
            with self.subTest(found):
                self.assertEqual(program.do("check_addition", **self.place(printer, **changed)),
                                 found)


if __name__ == "__main__":
    unittest.main()
