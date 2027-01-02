"""PenguinSlicer as a running connector meets it, on loopback: the routes of
contracts/connector-relay.md with answers a test gives, on Python's standard library, so that the
whole program can be run on Mac, Windows and Linux with nothing installed. The real relay's own
rules are not here: printer delivery's suite and the joined suite run the connector against it."""

import base64
import hashlib
import json
import threading

from programs import SYSTEM, PenguinSlicer, _Handler

GROUP, PAIRED_AT = "0123456789abcdef01234567", "2026-12-23T16:00:00Z"
ABILITIES = ("build_plate,camera_picture,connection_change,connection_value_access_code,connection_value_address,"
             "fault_codes,filament_sources,print_stop,printer_messages,printer_values,prusa_link,remove_files,"
             "several_printers,warning_answers")
#: Of an H2S, as the relay gives it.
FAMILY = {"standing": "seen", "start_address": "store", "upload_folder": "",
          "whole_report_every_s": 3, "reports": "whole"}
#: Of a P1, whose storage card is the root of its file port.
P1_FAMILY = {"standing": "believed", "start_address": "sdcard", "upload_folder": "",
             "whole_report_every_s": 300, "reports": "changes"}
#: And of an MK3S+.
PRUSA_FAMILY = {"standing": "believed", "start_address": None, "upload_folder": None,
                "whole_report_every_s": None, "reports": "prusalink"}


def token(connector):
    claims = {"connector": connector, "group": GROUP, "paired": PAIRED_AT}
    return base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=") + ".made-up"


class Relay(PenguinSlicer):
    """`say(...)` gives the next sync something to answer. `heard` is every request with a body, in
    order, as (route, body)."""

    def __init__(self):
        self.changed = threading.Condition()
        self.heard, self.waiting, self.files = [], [], {}
        #: The pairing code someone typed, the start gate's jobs that got a yes, and the printers of
        #: the connector as each answer names them, with the printed files to remove.
        self.typed, self.granted, self.printers, self.remove = None, [], [], []
        #: Whether a sync is held now, and the syncs that came meanwhile.
        self.holding, self.beside = False, []
        super().__init__()
        self.RequestHandlerClass = _Relay

    def say(self, **answer):
        with self.changed:
            self.waiting.append(answer)
            self.changed.notify_all()

    def job(self, name, printer, data, filename="bracket-20261223-1200.gcode.3mf", **more):
        """A delivery job for the next sync, its sliced file `data`."""
        path = f"/printer/download/{name}/a9c0e1d2b3f4a5c6d7e8f90a1b2c3d4e"
        self.files[path] = data
        self.say(jobs=[{"id": name, "printer": printer, "download_path": path, "filename": filename,
                        "created_at": 1766500000.0, "size": len(data),
                        "sha256": hashlib.sha256(data).hexdigest(), "cancel": False,
                        "start_granted": False, **more}])

    def note(self, route, body):
        with self.changed:
            self.heard.append((route, body))
            self.changed.notify_all()

    def wait_for(self, route, test=lambda body: True, *, process=None):
        """The first body `test` takes of that route's, waited for on the event of its coming."""
        def found():
            return [body for to, body in list(self.heard) if to == route and test(body)]

        with self.changed:
            self.changed.wait_for(lambda: found() or (process and process.poll() is not None))
            if not found():
                raise AssertionError(f"the connector ended and no such {route} came: "
                                     f"{[to for to, _ in self.heard][-20:]}; {process.communicate()[0]}")
            return found()[0]

    def wait_until(self, test):
        with self.changed:
            self.changed.wait_for(test)

    def events(self):
        """The connector's reports, in order."""
        return [report for route, body in self.heard if route == "telemetry"
                for report in body.get("reports", ())]

    def end(self):
        with self.changed:
            self.let_go.set()
            self.changed.notify_all()
        super().end()


class _Relay(_Handler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        if self.path in self.server.files:
            return self.answer(self.server.files[self.path])
        if self.path == "/printer/connector/ping":
            self.server.asked.append(self.path)
            return self.tell({"online": True, "waiting": False})
        super().do_GET()

    def do_POST(self):
        server = self.server
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        route = self.path.removeprefix("/printer/connector/")
        proven = self.headers.get("Authorization", "").startswith("Bearer ")
        server.note(route, {**body, "proven": proven} if route == "telemetry" else body)
        if route == "pair":
            if server.typed is None or body["code"] != server.typed:
                return self.tell({"error": "not paired"}, 404)
            return self.tell({"token": token(body["connector"]), "connector_name": "Shop",
                              "kept": [], "earlier_removed": False})
        if route == "telemetry":
            answer = {"accepted_through": max((r["n"] for r in body["reports"]), default=0)}
            messages = body.get("printer_messages")
            if messages:
                answer["printer_messages_through"] = max(message["seq"] for message in messages)
            return self.tell(answer)
        if not proven:
            return self.tell({"error": "repair"}, 401)
        if route == "sync":
            with server.changed:
                if body.get("hold"):
                    server.holding = True
                    server.changed.notify_all()
                    server.changed.wait_for(lambda: server.waiting or server.let_go.is_set())
                    server.holding = False
                elif server.holding:
                    server.beside.append(body)
                    server.changed.notify_all()
                said = server.waiting.pop(0) if server.waiting else {}
            return self.tell({"jobs": [], "printers": server.printers, "remove": server.remove, "holds": True,
                              "stopping": False, "printer_messages": True, "connector_name": "Shop",
                              "model_marks": {"093": "H2S"}, **said})
        if route in ("picture", "printer-values"):
            return self.answer(b"", 204)
        if route.endswith("/start"):
            server.granted.append(route.split("/")[1])
            return self.tell({"start": True, "outcome": "start"})
        if route.endswith("/ack"):
            return self.tell({"ok": True})
        return self.tell({"error": "no such route"}, 404)

    def tell(self, answer, status=200):
        self.answer(json.dumps(answer).encode(), status, **{"Content-Type": "application/json"})

    def answer(self, body, status=200, length=None, **headers):
        """Every answer names the abilities, the sliced file's too, and the program served, once there is
        one."""
        server = self.server
        if server.code:
            headers["X-PenguinSlicer-Connector"] = f"{SYSTEM}={server.code} {server.built}"
        super().answer(body, status, length, **headers, **{"X-PenguinSlicer-Abilities": ABILITIES})
