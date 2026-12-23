"""The fake front server's printer requests (contracts/wizard-front-server.md, "The printer, from
phase 5"), the Python twin of tests/fakes/printer.js: answered from the contract's example files
and a small model of the relay, with the same table of codes (tests/fakes/printer-codes.json), and
checked against the same cases (tests/fakes/printer-cases.json), so that the two fakes answer alike.

The printer's status is what the test sets (`set_printer`), but for a pairing and an unpairing,
which set it as the real one would; the user's own delivery jobs (`set_mine`) are what the test
sets; each delivery job known to the fake has its latest report (`set_delivery`, `feed_delivery`),
from which its report, its stream, a cancel and a stop-following are answered by the contract's
rules; a send is accepted or refused by the printer's status, in the order of the contract's
table. A test makes any code of the table the answer to the next request of a kind (`refuse`).
"""
import copy
import json
import re
import urllib.parse
from pathlib import Path

EXAMPLES = Path(__file__).resolve().parents[2] / "contracts" / "examples"
PRINTER_CODES = json.loads((Path(__file__).resolve().parents[1] / "tests" / "fakes" / "printer-codes.json").read_text(encoding="utf-8"))
FINAL = {"done", "failed", "cancelled"}
NOT_STARTED = {"waiting_for_connector", "waiting_for_printer", "waiting_for_earlier_print", "downloading", "uploading"}
PRINT_FIGURES = ("percent", "layer", "total_layers", "remaining_min", "expected_s", "fraction")
# The printer's word on a print under way, which the relay's report rebuilt from its record after
# a restart carries none of (delivery/relay, Relay.restore).
PRINTER_WORD = ("printer_stage", "printer_stage_label", "waiting_for", "waiting_label",
                "at_the_printer", "printer_error", "printer_error_meaning", "unrecognised")
OFFERED_CODE = "B6MQDN77"
# A print stop: the id of a watch of a print started at the printer, the states in which a press
# answers the same print stop, who asks (me.json's user) and when the fake's n-th was asked.
WATCH = re.compile(r"w[0-9a-f]{16}")
LIVE_STOP = {"asked", "given", "sent"}
ASKER = "Alex Chen"


def asked_at(n):
    return f"2026-11-28T18:40:{1 + n:02d}Z"

BY_STATE = {
    "no_printer": "delivery.not_paired",
    "offline": "delivery.connector_silent",
    "unreachable": "delivery.printer_unreachable",
    "not_understood": "delivery.printer_state_unrecognised",
    # a delivery job of the group in flight while the printer is not (yet) printing
    "sending": "delivery.job_in_flight",
    "starting": "delivery.job_in_flight",
    "preparing": "delivery.printer_busy",
    "heating": "delivery.printer_busy",
    "printing": "delivery.printer_busy",
    "waiting_for_person": "delivery.printer_paused",
}


def example(name):
    return json.loads((EXAMPLES / "wizard-front" / name).read_text(encoding="utf-8"))


def printer_kind(method, route):
    """The kind of a printer request, as printer-codes.json names them, or None."""
    if route == "/api/printer":
        return "status" if method == "GET" else None
    if route == "/api/printer/mine":
        return "mine" if method == "GET" else None
    if route == "/api/printer/pairing":
        return {"POST": "pair", "DELETE": "unpair"}.get(method)
    if route == "/api/printer/deliveries":
        return "send" if method == "POST" else None
    if route == "/api/printer/print-stop":
        return "print_stop" if method == "POST" else None
    if route == "/api/printer/warning-answer":
        return "warning_answer" if method == "POST" else None
    if route == "/api/printer/connection-change":
        return "connection_change" if method == "POST" else None
    m =re.fullmatch(r"/api/printer/deliveries/[\w-]+(/events|/cancel|/stop-following)?", route)
    if not m:
        return None
    if not m.group(1):
        return "delivery" if method == "GET" else None
    if m.group(1) == "/events":
        return "events" if method == "GET" else None
    return {"/cancel": "cancel", "/stop-following": "stop_following"}[m.group(1)] if method == "POST" else None


def read_code(code):
    """A pairing code as printer delivery reads it."""
    return re.sub(r"[\s-]", "", code).upper().replace("O", "0").replace("I", "1").replace("L", "1")


def refusal(kind, code, retry_after, error_report):
    """(status, body, headers) of `code` to a request of `kind`."""
    known = PRINTER_CODES["codes"][code]
    entry = next((e for e in PRINTER_CODES["examples"] if e["code"] == code and kind in e["kinds"]), None)
    if entry:
        body = example(entry["file"])
    else:
        body = error_report(code, retryable=known["retryable"], **({"action": known["action"]} if "action" in known else {}))
    wait = retry_after if retry_after is not None else (entry or {}).get("retry_after")
    if wait is None and code == "delivery.rate_limited":
        wait = 30
    if code == "delivery.rate_limited":
        # the sentence names the wait the header gives, as the relay writes it
        body = {**body, "remedy": wait_sentence(wait)}
    return known["status"], body, ({} if wait is None else {"Retry-After": str(wait)})


def wait_sentence(wait):
    """The remedy of a `delivery.rate_limited` with `Retry-After: wait` (the contract's
    "Limits": the wait in seconds up to 30, a minute from 31 to 60)."""
    if wait <= 30:
        return f"Wait {wait} {'second' if wait == 1 else 'seconds'}, then try again."
    return "Wait a minute, then try again."


def is_place(p):
    """A place as the front server takes it in a send: exactly {"kind": "external"}, or exactly
    kind "ams" with whole numbers `unit` and `slot` (never a boolean)."""
    if not isinstance(p, dict):
        return False
    if p.get("kind") == "external":
        return len(p) == 1
    whole = lambda v: isinstance(v, int) and not isinstance(v, bool)  # noqa: E731
    return p.get("kind") == "ams" and whole(p.get("unit")) and whole(p.get("slot")) and len(p) == 3


def parse(body):
    try:
        value = json.loads(body) if body else None
    except ValueError:
        return None
    return value if isinstance(value, dict) else None


def kept_of(delivery):
    if delivery.get("kept"):
        return delivery["kept"]
    return {"slice": delivery["slice"], "expires_at": "2026-11-28T22:00:00Z", "expires_in_s": 7200} if delivery["slice"] else None


class FakePrinter:
    def __init__(self, error_report):
        self.error_report = error_report
        self.printer = example("printer-no-printer.json")    # the body GET /api/printer answers
        self.mine = example("printer-mine-nothing.json")
        self.deliveries = {}                                 # id: {report, slice, sent_at}
        self.refusals = []                                   # [(kind, code, retry_after)], each met once
        self.offered = {OFFERED_CODE}
        self.paired_code = None
        self.accepted = 0
        self.print_stops = 0
        self.on_report = None

    def live(self):
        return next(((i, d) for i, d in self.deliveries.items() if d["report"]["state"] not in FINAL), None)

    def answer(self, method, path, headers, body):
        """("answer", status, body, headers), ("stream", id), or None when not a printer request."""
        route, _, query = path.partition("?")
        kind = printer_kind(method, route)
        if not kind:
            return None

        def refuse(code, retry_after=None):
            return ("answer", *refusal(kind, code, retry_after, self.error_report))

        def ok(status, content):
            return ("answer", status, content, {})

        group = headers.get("x-penguinslicer-group")
        if not group and not (method == "GET" and urllib.parse.parse_qs(query).get("group")):
            return refuse("front.group_not_allowed")
        for i, (k, code, wait) in enumerate(self.refusals):
            if k == kind:
                del self.refusals[i]
                return refuse(code, wait)
        m = re.match(r"/api/printer/deliveries/([\w-]+)", route)
        delivery_id = m.group(1) if m else None
        delivery = self.deliveries.get(delivery_id) if delivery_id else None
        if delivery_id and not delivery:
            return refuse("front.delivery_unknown")
        if kind == "status":
            return ok(200, self.status(query))
        if kind == "mine":
            return ok(200, self.mine)
        if kind == "pair":
            return self.pair(parse(body), ok, refuse)
        if kind == "unpair":
            if self.live():
                return refuse("delivery.unpair_while_printing")
            self.printer = example("printer-no-printer.json")
            self.paired_code = None
            return ok(200, example("printer-unpaired.json"))
        if kind == "send":
            return self.send(parse(body), ok, refuse)
        if kind == "delivery":
            return ok(200, {"progress": delivery["report"]})
        if kind == "events":
            return ("stream", delivery_id)
        if kind == "cancel":
            return self.cancel(delivery_id, delivery, ok, refuse)
        if kind == "print_stop":
            return self.print_stop(parse(body), ok, refuse)
        if kind == "warning_answer":
            return self.warning_answer(parse(body), ok, refuse)
        if kind == "connection_change":
            return self.connection_change(parse(body), ok, refuse)
        return self.stop_following(delivery_id, delivery, ok, refuse)

    def connection_change(self, body, ok, refuse):
        """POST /api/printer/connection-change, in part: the refusals a test asks for (above), a
        body without a printer, and a printer that is not the paired one's `id`; otherwise the
        `202` with the printer as it stands. The change itself is modelled by the Node fake
        (tests/fakes/printer.js), which the page's tests of a change use; no browser test sends
        one."""
        if body is None or not isinstance(body.get("printer"), str):
            return refuse("front.bad_request")
        printer = self.printer["printer"]
        if printer.get("id") is None or printer.get("id") != body["printer"]:
            return refuse("delivery.printer_unknown")
        return ok(202, self.printer)

    def print_stop(self, body, ok, refuse):
        """POST /api/printer/print-stop, as tests/fakes/printer.js's printStop answers it."""
        if body is None or not isinstance(body.get("print"), str):
            return refuse("front.bad_request")
        print_id = body["print"]
        delivery = self.deliveries.get(print_id)
        if not WATCH.fullmatch(print_id) and not delivery:
            return refuse("front.delivery_unknown")
        if delivery and delivery["report"]["state"] in FINAL:
            return refuse("delivery.already_finished")
        printer = self.printer["printer"]
        current = printer.get("current")
        if not current or (not delivery and current.get("print") != print_id):
            return refuse("delivery.nothing_printing")
        if delivery and (delivery["report"]["state"] == "queued" or delivery["report"]["stage"] in NOT_STARTED):
            return refuse("delivery.not_started")
        if current.get("print") != print_id:
            return refuse("delivery.nothing_printing")
        if current.get("stop_offered") is not True:
            return refuse("delivery.print_stop_unavailable")
        if (current.get("print_stop") or {}).get("state") in LIVE_STOP:
            return ok(202, self.printer)
        self.print_stops += 1
        print_stop = {"state": "asked", "by": {"name": ASKER, "you": True}, "asked_at": asked_at(self.print_stops), "error": None}
        self.printer = {"printer": {**printer, "current": {**current, "print_stop": print_stop}}}
        if delivery:
            report = delivery["report"]
            self.feed(print_id, {**report, "print_stop": print_stop, "sequence": report["sequence"] + 1})
        return ok(202, self.printer)

    def warning_answer(self, body, ok, refuse):
        """POST /api/printer/warning-answer, as tests/fakes/printer.js's warningAnswer answers it."""
        if body is None or not isinstance(body.get("print"), str) or not isinstance(body.get("warning"), str) \
                or body.get("answer") not in ("try_again", "ignore"):
            return refuse("front.bad_request")
        printer = self.printer["printer"]
        current = printer.get("current") or {}
        w = current.get("pause_warning") if current.get("print") == body["print"] else None
        if not w or w["id"] != body["warning"]:
            return refuse("delivery.warning_gone")
        if w["answer"] and w["answer"]["state"] != "lapsed":
            return ok(202, self.printer)
        if body["answer"] not in w["answers"]:
            return refuse("delivery.warning_gone")
        if w["set"] == "bed" and not (isinstance(body.get("picture"), str) and body.get("bed_checked") is True):
            return refuse("delivery.warning_needs_picture")
        answer = {"state": "asked", "answer": body["answer"], "by": {"name": ASKER, "you": True},
                  "asked_at": "2026-11-28T18:04:12Z", "error": None}
        self.printer = {"printer": {**printer, "current": {**current, "pause_warning": {**w, "answers": [], "answer": answer}}}}
        return ok(202, self.printer)

    def pair(self, body, ok, refuse):
        if body is None or not isinstance(body.get("code"), str):
            return refuse("front.bad_request")
        code = read_code(body["code"])
        if code == self.paired_code and self.printer["printer"]["pairing"] == "awaiting_connector":
            return ok(201, self.printer)
        if code not in self.offered:
            return refuse("delivery.pairing_code_unknown")
        if self.printer["printer"]["state"] != "no_printer":
            return refuse("delivery.already_paired")
        self.offered.discard(code)
        self.paired_code = code
        self.printer = example("printer-paired.json")
        return ok(201, self.printer)

    def status(self, query):
        """GET /api/printer, with or without `slice` (PR-13), as tests/fakes/printer.js's status."""
        printer = self.printer["printer"]
        if "for_plate" not in printer:
            return self.printer
        sliced = urllib.parse.parse_qs(query).get("slice")
        return {"printer": {**printer, "for_plate": printer["for_plate"] if sliced else None}}

    def plate_refusal(self, body, refuse):
        """The four refusals after the present ones, as tests/fakes/printer.js's plateRefusal."""
        printer = self.printer["printer"]
        for_plate = printer.get("for_plate")
        if isinstance(for_plate, dict) and isinstance(for_plate.get("refusal"), dict):
            return ("answer", 409, for_plate["refusal"], {})
        chosen = body.get("print_from")
        sources = printer.get("filament_sources")
        if chosen is None or not isinstance(sources, list):
            return None
        source = next((s for s in sources if s["place"] == chosen), None)
        if source is None:
            return refuse("delivery.filament_source_gone")
        if source["empty"]:
            return refuse("delivery.filament_source_empty")
        if not source["choosable"]:
            return refuse("delivery.filament_source_unnamable")
        return None

    def send(self, body, ok, refuse):
        if body is None or not isinstance(body.get("slice"), str):
            return refuse("front.bad_request")
        if "print_from" in body and not is_place(body["print_from"]):
            return refuse("front.bad_request")
        live = self.live()
        if live and live[1]["slice"] == body["slice"]:
            return ok(202, {"delivery": self.object(*live)})
        printer = self.printer["printer"]
        state = printer["state"]
        if state == "not_heard_from":
            # never reported when nothing has been heard from the connector since the pairing or the
            # front server's start (connector null), else the printer's status not yet known
            never = printer["pairing"] == "awaiting_connector" or printer.get("connector") is None
            return refuse("delivery.connector_never_reported" if never else "delivery.no_printer_status")
        current = printer.get("current")
        if state == "printing" and current and current.get("from_penguinslicer") \
                and all(current.get(f) is None for f in ("percent", "layer", "total_layers", "remaining_min")):
            # busy only once the printer's own report shows the print, as the relay reads it: a
            # delivery job of the group printing on the connector's word alone is still in flight
            return refuse("delivery.job_in_flight")
        if state in BY_STATE:
            return refuse(BY_STATE[state])
        if live:
            return refuse("delivery.job_in_flight")
        plate = self.plate_refusal(body, refuse)
        if plate:
            return plate
        accepted =example("printer-send-accepted.json")["delivery"]
        self.accepted += 1
        if self.accepted == 1 and accepted["id"] not in self.deliveries:
            delivery_id = accepted["id"]
        else:
            delivery_id = "j" + format(0x10000000 + self.accepted, "x")[-8:]
        self.deliveries[delivery_id] = {"report": {**accepted["progress"], "job": delivery_id}, "slice": body["slice"],
                                        "sent_at": accepted["sent_at"]}
        return ok(202, {"delivery": self.object(delivery_id, self.deliveries[delivery_id])})

    def object(self, delivery_id, d):
        ended = d["report"]["state"] in FINAL
        return {"id": delivery_id, "slice": d["slice"], "sent_at": d["sent_at"],
                "ended_at": d.get("ended_at", d["sent_at"]) if ended else None, "progress": d["report"]}

    def cancel(self, delivery_id, delivery, ok, refuse):
        report = delivery["report"]
        if report["state"] == "cancelled":
            return ok(200, {"progress": report})
        if report["state"] in FINAL:
            return refuse("delivery.already_finished")
        if report["state"] == "queued":
            final = {"job": delivery_id, "state": "cancelled", "stage": report["stage"], "stage_label": report["stage_label"],
                     "elapsed_s": report["elapsed_s"], "sequence": report["sequence"] + 1, "file": report["file"],
                     "printer_fault": None, "sliced_file_kept": kept_of(delivery)}
            self.feed(delivery_id, final)
            return ok(200, {"progress": final})
        if report["stage"] in NOT_STARTED:
            if not report.get("cancel_requested"):
                self.feed(delivery_id, {**report, "cancel_requested": True, "sequence": report["sequence"] + 1})
            return ok(202, {"progress": delivery["report"]})
        return refuse("delivery.cancel_too_late")

    def stop_following(self, delivery_id, delivery, ok, refuse):
        report = delivery["report"]
        if report["state"] == "failed" and (report.get("error") or {}).get("code") == "delivery.outcome_unknown":
            return ok(200, {"progress": report})
        if report["state"] in FINAL:
            return refuse("delivery.already_finished")
        if report["state"] == "queued" or report["stage"] in NOT_STARTED:
            return refuse("delivery.not_started")
        if not report.get("stale"):
            return refuse("delivery.still_reporting" if report["stage"] in ("printing", "waiting_for_person") else "delivery.start_not_shown_yet")
        outcome = example("printer-stop-following.json")["progress"]["error"]
        rest = {k: v for k, v in report.items() if k not in ("stale", "stale_age_s", "cancel_requested", "fraction", "expected_s")}
        # Every final report carries `printer_fault` (None: the printer's word stopped before any).
        final = {**rest, "state": "failed", "sequence": report["sequence"] + 1, "printer_fault": rest.get("printer_fault"),
                 "error": outcome, "sliced_file_kept": kept_of(delivery)}
        self.feed(delivery_id, final)
        return ok(200, {"progress": final})

    def feed(self, delivery_id, report):
        self.deliveries[delivery_id]["report"] = report
        if self.on_report:
            self.on_report(delivery_id, report)

    def restart(self, sequence):
        for d in self.deliveries.values():
            report = {k: v for k, v in d["report"].items() if k not in PRINT_FIGURES}
            report["sequence"] = sequence
            # A print under way comes back as the real relay rebuilds it from its record:
            # `printing`, with none of the printer's word until the connector's next sync.
            if (report.get("state") not in ("done", "failed", "cancelled")
                    and report.get("stage") in ("printing", "waiting_for_person")):
                report = {k: v for k, v in report.items() if k not in PRINTER_WORD}
                report["stage"] = "printing"
                report["stage_label"] = "Printing"
            d["report"] = report

    def snapshot(self, delivery_id):
        return copy.deepcopy(self.deliveries[delivery_id]["report"])
