"""The whole report before a start (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"Before every start"): on a printer whose family reports changes (or whose family is not
known), the printer link's `before_start(job)` asks one whole report through the gate and
waits, within PRINTER_WAIT_SECONDS, for a report with the main state that arrived after the
request; the chosen filament source is checked against it, and a slot emptied by a change
after the Send step read it ends the job unstarted. A printer that reports whole (the H2S) goes
on at once. Time is a fake clock; the printer's messages are played in the link's waits."""

import json

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl

from connector_fakes import JOB, FakeBambuPrinter, FakeClock, FakeMqtt

H2S_FAMILY = {'standing': 'seen', 'start_address': 'store', 'upload_folder': '',
              'whole_report_every_s': 3, 'reports': 'whole'}
P1_FAMILY = {'standing': 'believed', 'start_address': 'sdcard', 'upload_folder': '',
             'whole_report_every_s': 300, 'reports': 'changes'}

SLOT_1 = {'kind': 'ams', 'unit': 0, 'slot': 1}


def ams(tray_1_type='PLA'):
    return {'ams': [{'id': '0', 'tray': [{'id': '0', 'tray_type': 'PETG'},
                                         {'id': '1', 'tray_type': tray_1_type}]}],
            'tray_now': '0'}


WHOLE = {'gcode_state': 'IDLE', 'stg_cur': 255, 'ams': ams()}


class Hooked(FakeBambuPrinter):
    def __init__(self, *a):
        super().__init__(*a)
        self.mqtt_client = FakeMqtt()


class Printer:
    """The link over a library whose printer answers each request for a whole report, played
    in the link's waits (`answer` is what it says then, None for nothing)."""

    def __init__(self, family, answer=WHOLE, wait_s=None):
        self.clock = FakeClock()
        self.answer = answer
        self.before_answer = []
        self.sleeps = []
        kwargs = {} if wait_s is None else {'before_start_wait_s': wait_s}
        self.link = pr.PrinterLink('10.0.0.42', '01P00A', '12345678', printer_factory=Hooked,
                                   clock=self.clock, sleep=self.sleep, **kwargs)
        self.link.connect()
        self.mqtt = self.link._printer.mqtt_client
        self.mqtt.attempt_connects()
        self.link.take_family(family)
        self.answered = self.requests()

    def requests(self):
        mine = [1 for _t, payload, _q in self.mqtt._client.published
                if 'pushing' in json.loads(payload)]
        return len(mine) + self.library_requests

    library_requests = 0

    def say(self, report, msg):
        self.mqtt.delivers(json.dumps({'print': {**report, 'command': 'push_status',
                                                 'msg': msg}}).encode())

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.clock.advance(seconds)
        for report in self.before_answer:
            self.say(report, 1)
        self.before_answer = []
        if self.requests() > self.answered and self.answer is not None:
            self.answered = self.requests()
            self.say(self.answer, 0)


def pushall_counter(printer):
    def counted():
        printer.library_requests += 1
        return True
    printer.mqtt.pushall = counted
    printer.link._library_pushall = counted


def test_the_wait_is_the_run_loops_wait_for_the_printer():
    assert pr.BEFORE_START_WAIT_SECONDS == rl.PRINTER_WAIT_SECONDS


def test_a_printer_that_reports_whole_goes_on_at_once_with_no_request():
    printer = Printer(H2S_FAMILY)
    before = printer.requests()
    assert printer.link.before_start(dict(JOB, print_from=SLOT_1)) is None
    assert printer.requests() == before and printer.sleeps == []


def test_a_link_no_sync_answer_ever_told_its_family_is_the_h2ss_as_before():
    clock = FakeClock()
    one = pr.PrinterLink('10.0.0.42', '01P00A', '12345678', printer_factory=Hooked,
                         clock=clock, sleep=lambda s: (_ for _ in ()).throw(AssertionError))
    one.connect()
    assert one.before_start(dict(JOB, print_from=SLOT_1)) is None
    assert one._printer.pushalls == 0


def test_a_printer_of_changes_is_asked_a_whole_report_and_a_held_slot_goes_on():
    printer = Printer(P1_FAMILY)
    pushall_counter(printer)
    printer.clock.advance(300)                       # the gate is open
    printer.say({'mc_percent': 0}, 1)
    assert printer.link.before_start(dict(JOB, print_from=SLOT_1)) is None
    assert printer.library_requests == 1


def test_a_slot_emptied_by_a_change_after_the_send_step_ends_the_job_unstarted():
    printer = Printer(P1_FAMILY, answer={**WHOLE, 'ams': ams(tray_1_type='')})
    pushall_counter(printer)
    printer.clock.advance(300)
    refusal = printer.link.before_start(dict(JOB, print_from=SLOT_1))
    assert refusal['code'] == 'delivery.filament_source_empty'
    assert 'unit 0 slot 1' in refusal['detail'] and refusal['reason']


def test_a_slot_the_whole_report_no_longer_lists_is_gone():
    printer = Printer(P1_FAMILY, answer={**WHOLE, 'ams': {'ams': [], 'tray_now': '255'}})
    pushall_counter(printer)
    printer.clock.advance(300)
    refusal = printer.link.before_start(dict(JOB, print_from=SLOT_1))
    assert refusal['code'] == 'delivery.filament_source_gone'


def test_the_external_spool_or_no_choice_needs_only_the_fresh_report():
    for job in (dict(JOB, print_from={'kind': 'external'}), dict(JOB)):
        printer = Printer(P1_FAMILY, answer={'gcode_state': 'IDLE'})
        pushall_counter(printer)
        printer.clock.advance(300)
        assert printer.link.before_start(job) is None
        assert printer.library_requests == 1


def test_a_family_not_known_is_read_as_one_that_reports_changes():
    printer = Printer(None, answer={**WHOLE, 'ams': ams(tray_1_type='')})
    pushall_counter(printer)
    printer.clock.advance(300)
    refusal = printer.link.before_start(dict(JOB, print_from=SLOT_1))
    assert refusal['code'] == 'delivery.filament_source_empty'


def test_a_report_from_before_the_request_does_not_count():
    printer = Printer(P1_FAMILY, answer={**WHOLE, 'ams': ams(tray_1_type='')})
    pushall_counter(printer)
    # A whole report arrives on its own, before the request: it is not the fresh one.
    printer.say({**WHOLE}, 0)
    refusal = printer.link.before_start(dict(JOB, print_from=SLOT_1))
    assert refusal['code'] == 'delivery.filament_source_empty'
    assert printer.library_requests == 1


def test_a_start_soon_after_the_connection_asks_at_once_and_only_once():
    printer = Printer(P1_FAMILY)
    pushall_counter(printer)
    printer.clock.advance(210)                       # as on Fri 2027-01-01, a P1P
    assert printer.link.before_start(dict(JOB, print_from=SLOT_1)) is None
    assert (printer.library_requests, printer.sleeps) == (1, [1.0])
    # And a second send soon after the first.
    printer.clock.advance(60)
    assert printer.link.before_start(dict(JOB, print_from=SLOT_1)) is None
    assert (printer.library_requests, printer.sleeps) == (2, [1.0, 1.0])


def test_the_gap_begins_anew_at_a_starts_request_and_every_other_keeps_to_it():
    printer = Printer(P1_FAMILY)
    pushall_counter(printer)
    printer.clock.advance(100)
    printer.link.whole_report()                      # held, and then the start's stands for it
    assert printer.library_requests == 0
    assert printer.link.before_start(dict(JOB)) is None
    assert printer.library_requests == 1
    printer.link.whole_report()
    printer.clock.advance(298)
    printer.link.snapshot()
    assert printer.library_requests == 1             # 299 s after the start's
    printer.clock.advance(1)
    printer.link.snapshot()
    assert printer.library_requests == 2


def test_a_start_while_the_connection_is_lost_asks_as_soon_as_it_is_back():
    printer = Printer(P1_FAMILY)
    pushall_counter(printer)
    printer.mqtt.drops()
    sleep = printer.link._sleep

    def back_after_five(seconds):
        sleep(seconds)
        if len(printer.sleeps) == 5:
            assert printer.library_requests == 0
            printer.mqtt.attempt_connects()
    printer.link._sleep = back_after_five
    assert printer.link.before_start(dict(JOB)) is None
    assert (printer.library_requests, len(printer.sleeps)) == (1, 6)


def test_an_interrupted_wait_ends_at_its_next_look():
    printer = Printer(P1_FAMILY, answer=None)
    pushall_counter(printer)
    word = printer.link.before_start(dict(JOB), interrupted=lambda: len(printer.sleeps) == 3)
    assert word is pr.INTERRUPTED and printer.sleeps == [1.0] * 3
    assert printer.library_requests == 1


def test_no_fresh_report_within_the_wait_ends_the_job_unstarted():
    printer = Printer(P1_FAMILY, answer=None, wait_s=60)
    pushall_counter(printer)
    printer.clock.advance(300)
    refusal = printer.link.before_start(dict(JOB, print_from=SLOT_1))
    assert refusal['code'] == 'delivery.printer_unreachable_at_start'
    assert 60 <= sum(printer.sleeps) <= 61


def test_a_link_with_no_merge_of_its_own_reads_the_librarys_report():
    clock = FakeClock()
    sleeps = []
    one = pr.PrinterLink('10.0.0.42', '01P00A', '12345678', printer_factory=FakeBambuPrinter,
                         clock=clock, sleep=lambda s: (sleeps.append(s), clock.advance(s)),
                         before_start_wait_s=10)
    one.connect()
    one.take_family(P1_FAMILY)
    one._printer.report = dict(WHOLE)
    refusal = one.before_start(dict(JOB, print_from=SLOT_1))
    # No hook says when a report arrived: the wait ends unanswered.
    assert refusal['code'] == 'delivery.printer_unreachable_at_start'
