"""Outages played to the connector's looking: three printers on a network of the test's, its devices, its
ports and what each system's tools print. After each step what it looked at and in which order, what it
told and wrote, the address it moved to and what it would say in a sync are those recorded (recorded.py says
how a record is written again).

A tool that says nothing, or something that is not known, is not played here: src/observe/tests.rs."""

import collections
import random
import sys
import unittest
from pathlib import Path

import recorded

TOOLS = Path(__file__).parent / "fixtures" / "tools"
SERIAL, OTHER_SERIAL, THIRD_SERIAL = "01P00A00004F2A", "01P00A00009C31", "01P00A0000AAAA"
PRINTERS = [{"printer": f"p{number:016x}", "address": f"192.168.1.{40 + number}", "serial": serial,
             "access_code": f"OLDCODE{number}"}
            for number, serial in enumerate((SERIAL, OTHER_SERIAL, THIRD_SERIAL))]
SYSTEMS = ("Windows", "macOS", "Linux")
REASONS = ("refused", "timeout", "no_route", "name", "tls", "access_code", "other")


def printed(system):
    return {tool: (TOOLS / system / f"{name}.txt").read_text(encoding="utf-8")
            for tool, name in (("ping", "ping_silent"), ("answered", "ping_answered"),
                               ("neighbours", "neighbours"), ("network", "network"), ("route", "route"))}


PRINTED = {system: printed(system) for system in SYSTEMS}
# As its tools end their lines.
PRINTED["Windows"] = {tool: text.replace("\n", "\r\n") for tool, text in PRINTED["Windows"].items()}


# -- what is played ------------------------------------------------------------------------------

def network(system="Linux", *, devices=None, own="192.168.1.23", login="silent", opens=False, **tools):
    return ["network", {"system": system, "own": own, "opens": opens, "login": login, "devices": devices or {},
                        "tools": {**{tool: PRINTED[system][tool]
                                     for tool in ("ping", "neighbours", "network", "route")}, **tools}}]


def drawn_network(draw):
    """A computer of any system, at home or elsewhere, each tool answering or not to be run."""
    system = draw.choice(SYSTEMS)
    of = PRINTED[system]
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
                  ping=PRINTED[system]["answered"])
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


def but_for_ages(said):
    """What is recorded of a step of a night, where every age goes on at every step: the ages by one digest."""
    def parted(value, ages):
        if not isinstance(value, dict):
            return value
        ages += [item for name, item in value.items() if name.endswith("age_s")]
        return {name: parted(item, ages) for name, item in value.items() if not name.endswith("age_s")}
    printers = {}
    for number, own in enumerate(said["printers"]):
        ages = []
        printers[number] = {**parted(own, ages), "ages": recorded.digest(ages)}
    return recorded.short({**said, "printers": printers})


class Outages(unittest.TestCase):
    def hold(self, name, steps, shown):
        """Hold them, and say what was seen: the notes, the cases and the results of a change."""
        steps = list(steps)
        said = recorded.said_by(self, "looks-at-a-network", steps, first=[{"printers": PRINTERS}])
        recorded.hold(self, f"outages/{name}", steps, said, shown)
        seen = collections.Counter()
        for one in said:
            seen.update(told[1] for told in one["told"] if told[0] == "note")
            seen.update(own["outage"]["case"] for own in one["printers"])
            seen.update(result for own in one["printers"] if own["change"]
                        for result in own["change"]["results"].values() if result)
        return seen

    def test_a_night_on_each_system(self):
        for system in SYSTEMS:
            with self.subTest(system):
                self.assertEqual(self.hold(f"night-{system}", a_night(system), but_for_ages)["printer_followed"], 2)

    def test_anything_in_any_order(self):
        seen = collections.Counter()
        for seed in (9, 12, 25):
            with self.subTest(seed):
                seen += self.hold(f"drawn-{seed}", at_random(seed, 1500), recorded.digests)
        # Everything there is to be said was said.
        self.assertLessEqual({
            "access_code_rejected", "connected_no_status", "connector_computer_moved", "other_device",
            "blocked_on_computer", "printer_not_accepting", "no_answer", "not_known", "printer_followed",
            "printer_follow_refused", "applied", "rejected", "pending", "address_silent", "address_other_serial",
            "not_this_printer", "connection_change_unread", "printer_certificate", "printer_tls"}, set(seen))


if __name__ == "__main__":
    sys.exit(unittest.main())
