"""The same outages played to the Python connector's looking and to the Rust one: three printers on a
network of the test's, its devices, its ports and what each system's tools print. After each step both
looked at the same things in the same order, told and wrote the same, moved to the same address, and
would say the same in a sync. Each expected value is the Python connector's own.

What the Rust connector does on purpose otherwise has tests of its own there (src/observe/tests.rs,
src/outage.rs), and is not played here: a tool that says nothing, or something that is not known."""

import collections
import json
import os
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import connector_python
from programs import EXE, HANG_GUARD_S

FIXTURES = Path(__file__).resolve().parents[2] / "connector" / "tests" / "fixtures"
SERIAL, OTHER_SERIAL, THIRD_SERIAL = "01P00A00004F2A", "01P00A00009C31", "01P00A0000AAAA"
PRINTERS = [{"printer": f"p{number:016x}", "address": f"192.168.1.{40 + number}", "serial": serial,
             "access_code": f"OLDCODE{number}"}
            for number, serial in enumerate((SERIAL, OTHER_SERIAL, THIRD_SERIAL))]
STARTS_AT = (1000.0, 1_766_500_000.0)
SYSTEMS = ("Windows", "macOS", "Linux")
REASONS = ("refused", "timeout", "no_route", "name", "tls", "access_code", "other")


def recorded(system):
    return {tool: (FIXTURES / "tools" / system / f"{name}.txt").read_text(encoding="utf-8")
            for tool, name in (("ping", "ping_silent"), ("answered", "ping_answered"),
                               ("neighbours", "neighbours"), ("network", "network"), ("route", "route"))}


RECORDED = {system: recorded(system) for system in SYSTEMS}
# As its tools end their lines.
RECORDED["Windows"] = {tool: text.replace("\n", "\r\n") for tool, text in RECORDED["Windows"].items()}


class PythonLooking:
    """The Python connector's parts, put together as its `__main__` does."""

    def __init__(self, folder):
        self.of = of = connector_python.looking()
        self.folder, (self.now, self.wall) = Path(folder), STARTS_AT
        self.told, self.looks, self.saved, self.network = [], [], [], {}
        self.batch = None
        self.shown = {name: of.certificate.read((FIXTURES / "certificates" / f"serial-{name}.der").read_bytes())
                      for name in ("4f2a", "9c31")}
        self.tools = of.observe.Tools(
            open_port=self.open_port, run=self.run, own_address=lambda host: self.network["own"],
            read_certificate=self.certificate, system_opens=lambda host, port: self.network["opens"],
            clock=lambda: self.now, pool=self)
        searcher = of.looking.Searcher()
        self.configs = [of.config.PrinterSettings(
            printer=own["printer"], printer_ip=own["address"], printer_serial=own["serial"],
            access_code=own["access_code"]) for own in PRINTERS]
        self.written = self.settings()
        self.printers = [self.looking(config, searcher) for config in self.configs]

    def looking(self, config, searcher):
        outage = self.of.outage.Outage(clock=lambda: self.now, wall=lambda: self.wall)
        return self.of.looking.Looking(
            config, Link(config), self, tools=self.tools, outage=outage, clock=lambda: self.now,
            wall=lambda: self.wall, save_settings=lambda _: self.save(),
            last_path=self.of.last_connection.path_in(str(self.folder), config.printer),
            connector_id="d3f8a61c09b27e450", login=self.login, printer_id=lambda: config.printer,
            searcher=searcher)

    def settings(self):
        return [[own.printer_ip, own.access_code, own.printer_found_by, own.printer_found_at]
                for own in self.configs]

    def save(self):
        # The Rust connector does not write a file again that stays as it is.
        if self.settings() != self.written:
            self.written = self.settings()
            self.saved.append(self.written)

    # -- its telling

    def say(self, text):
        self.told.append(["screen", text])

    def note(self, kind, text, /, **fields):
        self.told.append(["note", kind, text, fields])

    def note_error(self, doing, error, **_):
        raise error

    def add_secret(self, code):
        self.told.append(["secret", code])

    # -- the network, each look taking what the Rust tests' network takes

    def takes(self, seconds):
        if self.batch is None:
            self.now, self.wall = self.now + seconds, self.wall + seconds
        else:
            self.batch = max(self.batch, seconds)

    def map(self, look, items):
        self.batch = 0.0
        looked = [look(item) for item in items]
        took, self.batch = self.batch, None
        self.takes(took)
        return looked

    def shutdown(self, wait=True):
        pass

    def reach(self, host, limit_s, answers_s):
        there = self.network["devices"].get(host)
        self.takes(limit_s if there is None else answers_s)
        if there is None:
            raise TimeoutError("timed out")
        if there == "refuses":
            raise ConnectionRefusedError(111, "Connection refused")
        if there == "no_route":
            raise OSError(self.of.observe.errno.EHOSTUNREACH, "No route to host")
        return self.shown[there]

    def open_port(self, host, port, limit_s):
        self.looks.append(["port", host, port])
        self.reach(host, limit_s, 0.002)
        return open(os.devnull)

    def certificate(self, host, port, limit_s):
        self.looks.append(["certificate", host, port])
        return self.reach(host, limit_s, 0.01)

    def run(self, argv, _limit_s):
        self.looks.append(["tool", list(argv)])
        tool = {"ping": "ping", "netsh": "neighbours", "arp": "neighbours", "ipconfig": "network",
                "ifconfig": "network"}.get(argv[0]) or {"neigh": "neighbours", "-o": "network"}.get(argv[1], "route")
        output = self.network["tools"][tool]
        if tool == "ping":
            self.takes(0.003 if output and ("bytes from" in output or "TTL=" in output) else 2.0)
        return output

    def login(self, host, _port, code, _limit_s, *, context):
        self.looks.append(["login", host, code])
        if self.network["login"] == "refused":
            raise self.of.connection_check.LoginRefused("Not authorized")
        if self.network["login"] == "silent":
            raise TimeoutError("timed out")
        return open(os.devnull)

    # -- the steps

    def do(self, what, *given):
        if what == "network":
            self.network, = given
            self.tools.os_name = self.network["system"]
        elif what == "waits":
            self.takes(given[0])
        elif what == "in_the_way":
            return self.in_the_way(*given)
        else:
            looking, given = self.printers[given[0]], given[1:]
            if what == "event":
                self.event(looking, *given)
            elif what == "announced":
                looking.announced(dict(zip(("serial", "model", "name", "ip"), given)))
            elif what == "ticks":
                looking.tick()
            elif what == "change":
                looking.changes.given(*given)
            elif what == "synced":
                looking.changes.synced(looking.changes.report())
            elif what == "stops":
                looking.stop()
        return None

    def event(self, looking, name, *given):
        if name == "message":
            looking.heard()
            # The Rust connector forgets with an outage that another printer's search looked for this
            # one: the Python one would then leave out the first search of the next.
            looking._shared_search = False
        elif name == "other_serial":
            error = Exception()
            error.serial_end = given[1]
            looking.other_serial(given[0], error)
        elif name == "certificate":
            port, common_name, issuer = given
            looking.certificate(port, self.of.certificate.Certificate(common_name, issuer, "f318"))
        elif name == "secured":
            port, tls_version, cipher = given
            looking.secured(port, {"tls_version": tls_version, "cipher": cipher, "certificate_version": 3,
                                   "key_type": "RSA 2048"})
        else:
            looking.on_connection(name, **({"reason": given[0]} if given else {}))

    def in_the_way(self, system, kind, status):
        failure = {"no_route": OSError(self.of.observe.errno.EHOSTUNREACH, "x"), "refused": ConnectionRefusedError(
            self.of.observe.errno.ECONNREFUSED, "x"), "timeout": TimeoutError("timed out")}[kind]
        platform = {"Windows": "win32", "macOS": "darwin", "Linux": "linux"}.get(system, "x")

        def ran(argv, limit_s):
            if status is None:
                raise OSError("no such tool")
            return status
        found = self.of.system_check.in_the_way(platform, failure, "192.168.1.40", 8883, run_tool=ran)
        return found and found.sentence

    def all(self, answer):
        printers = []
        for looking, config in zip(self.printers, self.configs):
            keys = looking.snapshot_keys({"state": "unreachable"})
            change = keys.pop("connection_change")
            if change:
                end = change.pop("other_serial_end")
                change = {**change, "printer": config.printer, "existing": None,
                          **({"other_serial_end": end} if end else {})}
            link = looking.link
            printers.append({**keys, "change": change, "moves": link.moves[:], "name": link.name,
                             "model": link.model, "address": link.ip})
            link.moves.clear()
        files = {path.name: json.loads(path.read_text(encoding="utf-8")) for path in self.folder.iterdir()}
        kept = {"told": self.told[:], "looks": self.looks[:], "saved": self.saved[:]}
        for own in (self.told, self.looks, self.saved):
            own.clear()
        return {"answer": answer, **kept, "files": files, "printers": printers}


class Link:
    """What the looking uses of the printer's connection, with each place it is then made at."""

    def __init__(self, config):
        self.config, self.ip, self.name, self.model, self.moves = config, config.printer_ip, None, None, []

    def move_to(self, address, found_by=None):
        self.ip = address
        self.moves.append([address, self.config.access_code])

    def use_access_code(self, code):
        self.moves.append([self.ip, code])


# -- what is played ------------------------------------------------------------------------------

def network(system="Linux", *, devices=None, own="192.168.1.23", login="silent", opens=False, **tools):
    return ["network", {"system": system, "own": own, "opens": opens, "login": login, "devices": devices or {},
                        "tools": {**{tool: RECORDED[system][tool]
                                     for tool in ("ping", "neighbours", "network", "route")}, **tools}}]


def drawn_network(draw):
    """A computer of any system, at home or elsewhere, each tool answering or not to be run."""
    system = draw.choice(SYSTEMS)
    of = RECORDED[system]
    own = draw.choice(["192.168.1.23"] * 5 + ["192.168.7.23", "10.0.0.23", None])
    size = {"Linux": ("/24", "/{}"), "Windows": ("255.255.255.0", "255.255.255.{}"),
            "macOS": ("0xffffff00", "0xffffff{:02x}")}[system]
    prefix = draw.choice([24, 24, 24, 27, 30])
    mask = 256 - 2 ** (32 - prefix)
    networks = [of["network"].replace("192.168.1.23", own or "192.168.1.23").replace(
        size[0], size[1].format(prefix if system == "Linux" else mask))] * 6
    mac = {"Linux": "02:00:00:4f:2a:01", "Windows": "02-00-00-4f-2a-01", "macOS": "2:0:0:4f:2a:1"}[system]
    entries = of["neighbours"]
    # Whether an entry counts depends on its standing, and on a Mac on the ping.
    entries = [entries, entries.replace("STALE", "REACHABLE").replace("Stale", "Reachable"),
               entries.replace("STALE", "REACHABLE").replace("Stale", "Reachable").replace(mac, mac[:-1] + "9"),
               "\n".join(line for line in entries.split("\n") if "192.168.1.40" not in line)]
    routes = [of["route"]] * 4 + [of["route"].replace("192.168.1.1 ", "192.168.1.254 ")]
    there = [f"192.168.1.{last}" for last in (1, 2, 23, 40, 40, 41, 42, 57, 61, 130)] + ["192.168.7.9", "a.local"]
    devices = {address: draw.choice(["4f2a", "4f2a", "9c31", "9c31", "refuses", "no_route"])
               for address in draw.sample(there, draw.randint(0, 5))}

    def maybe(outputs):
        return draw.choice([*outputs, *outputs, None])
    return network(system, devices=devices, own=own, login=draw.choice(["accepted", "refused", "silent"]),
                   opens=system == "macOS" and draw.random() < 0.3, ping=maybe([of["ping"], of["ping"], of["answered"]]),
                   neighbours=maybe(entries), network=maybe(networks), route=maybe(routes))


def drawn_change(draw, number):
    # A change given again is the same one.
    ident = f"c{draw.randint(max(0, number - 40), number):016x}"
    draw = random.Random(ident)
    values = {}
    if draw.random() < 0.6:
        values["address"] = draw.choice([f"192.168.1.{last}" for last in (40, 41, 57, 61)] + ["a.local", "a b"])
    if draw.random() < 0.6:
        values["access_code"] = draw.choice(["NEWCODE1", "NEWCODE2", "abc", 12345678])
    return draw.choice([{"id": ident,
                         "printer": draw.choice([own["printer"] for own in PRINTERS] * 3 + [SERIAL, ""]),
                         "values": values}] * 12 + ["x", 5, 1.5, True, [], {"id": "c1", "b": 2}])


def at_random(seed, steps):
    """Anything in any order."""
    draw = random.Random(seed)
    yield drawn_network(draw)
    for number in range(steps):
        which = draw.choice([0, 0, 1, 2])
        what = draw.choices(["ticks", "waits", "failed", "event", "network", "announced", "change", "synced",
                             "certificate", "secured", "other_serial", "in_the_way"],
                            [40, 22, 14, 10, 8, 6, 5, 4, 1, 1, 2, 1])[0]
        port = draw.choice(["status", "file"])
        if what == "ticks" or what == "synced":
            yield [what, which]
        elif what == "waits":
            yield [what, draw.choice([0.5, 1, 9, 10, 55, 60, 60, 300, 600, 1800, 40000])]
        elif what == "failed":
            yield ["event", which, "attempting"]
            yield ["waits", draw.choice([0, 0.2, 0.5, 1.5, 2.5, 5])]
            yield ["event", which, what, draw.choice([*REASONS, "timeout", "timeout", "timeout", "no_route"])]
        elif what == "event":
            yield [what, which, draw.choice(["attempting", "connected", "message", "message", "lost", "lost"])]
        elif what == "network":
            yield drawn_network(draw)
        elif what == "announced":
            yield [what, which, draw.choice([PRINTERS[which]["serial"], SERIAL.lower(), OTHER_SERIAL, " "]),
                   draw.choice(["H2S", ""]), draw.choice(["Shop", "Lab", ""]),
                   draw.choice([f"192.168.1.{last}" for last in (40, 41, 57, 61)] + [""])]
        elif what == "change":
            yield [what, which, drawn_change(draw, number)]
        elif what == "certificate":
            yield ["event", which, what, port, draw.choice([SERIAL, "", "AB"]),
                   draw.choice(["BBL CA", "", f"Device {SERIAL}", f"x{SERIAL.lower()}y"])]
        elif what == "secured":
            yield ["event", which, what, port, draw.choice(["TLSv1.2", None]), draw.choice(["A", "B", None])]
        elif what == "other_serial":
            yield ["event", which, what, port, draw.choice(["9C31", ""])]
        else:
            yield [what, draw.choice([*SYSTEMS, "x"]), draw.choice(["no_route", "no_route", "refused", "timeout"]),
                   draw.choice([0, 0, 1, None])]


def a_night(system):
    """Two printers go away, and come back at other addresses, one after the other."""
    yield network(system, devices={"192.168.1.40": "4f2a", "192.168.1.41": "9c31"},
                  ping=RECORDED[system]["answered"])
    for which in (0, 1):
        yield ["event", which, "connected"]
        yield ["event", which, "message"]
        yield ["ticks", which]
    yield network(system)
    for minute in range(400):
        for which in (0, 1):
            if minute % 2 == 0:
                yield ["event", which, "failed", "timeout"]
            yield ["ticks", which]
        yield ["waits", 60]
        if minute == 100:
            yield network(system, devices={"192.168.1.57": "4f2a"})
        if minute == 130:
            yield ["event", 0, "message"]
        if minute == 200:
            yield network(system, devices={"192.168.1.57": "4f2a", "192.168.1.61": "9c31"})


class NetworkAlike(unittest.TestCase):
    maxDiff = 4000

    def alike(self, steps):
        steps = list(steps)
        program = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / ("looks-at-a-network" + EXE)
        ran = subprocess.run([program], input="".join(json.dumps(own) + "\n" for own in [{"printers": PRINTERS}, *steps]).encode(),
                             capture_output=True, timeout=HANG_GUARD_S)
        self.assertEqual(ran.returncode, 0, ran.stderr.decode()[-2000:])
        rust = [json.loads(line) for line in ran.stdout.decode().split("\n")[:-1]]
        self.assertEqual(len(rust), len(steps))
        seen, secrets = collections.Counter(), set()
        with tempfile.TemporaryDirectory() as folder:
            python = PythonLooking(folder)
            for number, (step, got) in enumerate(zip(steps, rust, strict=True)):
                expected = json.loads(json.dumps(python.all(python.do(*step))))
                where = f"after step {number}, {str(step)[:300]}"
                # The Rust connector is told of a change's access code each time the change is given.
                got["told"] = [told for told in got["told"] if told[0] != "secret" or told[1] not in secrets]
                expected["told"] = [told for told in expected["told"] if told[0] != "secret" or told[1] not in secrets]
                secrets.update(told[1] for told in expected["told"] if told[0] == "secret")
                for name, value in expected.items():
                    self.assertEqual(got[name], value, f"{name} {where}")
                seen.update(told[1] for told in expected["told"] if told[0] == "note")
                seen.update(own["outage"]["case"] for own in expected["printers"])
                seen.update(result for own in expected["printers"] if own["change"]
                            for result in own["change"]["results"].values() if result)
        return seen

    def test_a_night_on_each_system(self):
        for system in SYSTEMS:
            with self.subTest(system):
                self.assertEqual(self.alike(a_night(system))["printer_followed"], 2)

    def test_anything_in_any_order(self):
        seen = collections.Counter()
        for seed in (9, 12, 25):
            with self.subTest(seed):
                seen += self.alike(at_random(seed, 1500))
        # Everything there is to be said was said.
        self.assertLessEqual({
            "access_code_rejected", "connected_no_status", "connector_computer_moved", "other_device",
            "blocked_on_computer", "printer_not_accepting", "no_answer", "not_known", "printer_followed",
            "printer_follow_refused", "applied", "rejected", "pending", "address_silent", "address_other_serial",
            "not_this_printer", "connection_change_unread", "printer_certificate", "printer_tls"}, set(seen))


if __name__ == "__main__":
    sys.exit(unittest.main())
