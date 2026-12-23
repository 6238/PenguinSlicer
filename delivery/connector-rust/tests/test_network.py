"""A printer that goes away, against simulated printers on loopback, a network of six addresses. The
Rust tests hold what is decided and what is said; this shows what no fake network can: that the ports,
the certificates and the logins of a real other end bring the connector to its printer again, and that
no other device there is ever sent a login.

The Rust side is tests/programs/looks_at_a_network.rs, driven by a line for each step."""

import json
import os
import socket
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from programs import EXE, HANG_GUARD_S
from test_connections import CERTIFICATES, simulated

SERIAL, OTHER_SERIAL = "0930SIM00004F2A", "0930SIM00009C31"
CODE, NEW_CODE = "73915820", "NEWCODE9"
PRINTER = "p0123456789abcdef"


def there_is(address):
    try:
        with socket.create_server((address, 0)):
            return True
    except OSError:
        return False


class Program:
    def __init__(self, case, printer):
        path = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / ("looks-at-a-network" + EXE)
        self.process = subprocess.Popen([path], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
                                        encoding="utf-8")
        case.addCleanup(self.end)
        self.give({"loopback": True, "printers": [{
            "printer": PRINTER, "address": printer.host, "serial": SERIAL, "access_code": CODE,
            "mqtt": printer.mqtt_port, "ftps": printer.ftps_port}]})
        self.saved, self.notes = [], []

    def give(self, line):
        self.process.stdin.write(json.dumps(line) + "\n")
        self.process.stdin.flush()

    def do(self, what, *given):
        """The printer's part of what is then said."""
        self.give([what, *given])
        said = json.loads(self.process.stdout.readline())
        self.saved += [printers[0][:2] for printers in said["saved"]]
        self.notes += [told[1:] for told in said["told"] if told[0] == "note"]
        return said["printers"][0]

    def noted(self, kind):
        return [fields for own, _text, fields in self.notes if own == kind]

    def change(self, number, **values):
        """Its results."""
        self.do("change", 0, {"id": f"c{number:016x}", "printer": PRINTER, "values": values})
        return self.do("ticks", 0)["change"]["results"]

    def end(self):
        self.process.stdin.close()
        try:
            self.process.wait(HANG_GUARD_S)
        finally:
            self.process.kill()
            self.process.stdout.close()


@unittest.skipUnless(there_is("127.0.0.2"), "this system's loopback has one address")
class Network(unittest.TestCase):
    def setUp(self):
        patched = mock.patch.object(simulated, "_make_certificate", CERTIFICATES)
        patched.start()
        self.addCleanup(patched.stop)

    def printer(self, serial=SERIAL, **settings):
        printer = simulated.SimulatedPrinter("whole_print", serial=serial, access_code=CODE, **settings)
        self.addCleanup(printer.stop)
        return printer

    def test_the_printer_is_found_again_and_no_other_device_is_sent_a_login(self):
        printer = self.printer().start()
        other = self.printer(OTHER_SERIAL, host="127.0.0.3").start(
            mqtt_port=printer.mqtt_port, ftps_port=printer.ftps_port)
        program = Program(self, printer)
        program.do("until", 0, "status")
        program.do("ticks", 0)
        self.assertEqual(program.noted("printer_certificate")[0]["serial_end"], "4F2A")

        # It starts again at a second address, its status port closed until it has.
        printer.move_to("127.0.0.2", status_port_late=True)
        program.do("until", 0, "failed")
        self.assertEqual(program.do("ticks", 0)["outage"]["case"], "printer_not_accepting")
        program.do("waits", 60)
        said = program.do("ticks", 0)
        self.assertEqual((said["outage"]["search"], said["address"]),
                         ({"age_s": 0, "addresses": 6, "found": False}, "127.0.0.1"))
        self.assertEqual(program.noted("printer_follow_refused"), [
            {"address": "127.0.0.3", "found_by": "searched", "other_serial_end": "9C31"}])

        # Neither of these is the printer's address, whoever typed it.
        self.assertEqual(program.change(1, address="127.0.0.3"), {"address": "address_other_serial"})
        self.assertEqual(program.change(2, address="127.0.0.4"), {"address": "address_silent"})
        self.assertEqual(program.saved, [])

        printer.open_status_port()
        program.do("waits", 60)
        said = program.do("ticks", 0)
        self.assertEqual((said["address"], program.saved), ("127.0.0.2", [["127.0.0.2", CODE]]))
        program.do("until", 0, "status")
        self.assertEqual(printer.logins[-1], ("mqtt", True))
        self.assertEqual(other.logins, [])

    def test_an_access_code_is_kept_once_the_printer_took_it(self):
        printer = self.printer().start()
        program = Program(self, printer)
        program.do("until", 0, "status")
        program.do("ticks", 0)
        printer.set_access_code(NEW_CODE)
        printer.drop_mqtt()
        program.do("until", 0, "failed")
        self.assertEqual(program.do("ticks", 0)["outage"]["case"], "access_code_rejected")
        self.assertEqual(program.change(1, access_code="WRONG001"), {"access_code": "rejected"})
        self.assertEqual(program.saved, [])
        self.assertEqual(program.change(2, access_code=NEW_CODE), {"access_code": "applied"})
        self.assertEqual(program.saved, [["127.0.0.1", NEW_CODE]])
        program.do("until", 0, "status")

    def test_an_access_code_is_not_sent_to_another_device_at_the_printers_address(self):
        other = self.printer(certificate_serial=OTHER_SERIAL).start()
        program = Program(self, other)
        program.do("until", 0, "failed")
        self.assertEqual(program.do("ticks", 0)["outage"]["case"], "other_device")
        self.assertEqual(program.change(1, access_code=NEW_CODE), {"access_code": "pending"})
        self.assertEqual((program.saved, other.logins), ([], []))


if __name__ == "__main__":
    sys.exit(unittest.main())
