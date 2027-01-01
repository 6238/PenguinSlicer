"""The seams unit 2A of the build before other Onshape groups landed in the printer connector, for
unit 2N, which fills them in printer.py without editing run_loop.py or __main__.py: the run
loop asks the printer link `before_start(job)` once before the start gate, asks for every whole
report through the link's `whole_report()`, and acknowledges with the link's `start_answer`
when it has one; `run --whole-report-seconds`, hidden from --help, reaches the link. The
link's defaults answer as the connector did before."""

import argparse

from penguin_delivery_connector import __main__ as main_mod
from penguin_delivery_connector import printer as pr

from connector_fakes import JOB, SUFFIXED, FakePrinter
from test_connector_cli import FakePrinterLink, RunTestCase
from test_connector_job_flow import FlowTestCase


# -- the link's defaults ------------------------------------------------------------------------

def test_the_links_defaults_answer_ready_and_no_start_answer():
    link = pr.PrinterLink('10.0.0.42', '01P00A', 'not-a-code')
    assert link.before_start(dict(JOB)) is None
    assert link.start_answer(JOB['id']) is None
    assert link.whole_report_seconds == pr.WHOLE_REPORT_SECONDS == 300


def test_a_whole_report_is_the_request_for_one_as_before(monkeypatch):
    link = pr.PrinterLink('10.0.0.42', '01P00A', 'not-a-code', whole_report_seconds=3)
    asked = []
    monkeypatch.setattr(link, 'request_report', lambda: asked.append(1))
    link.whole_report()
    assert asked == [1]
    assert link.whole_report_seconds == 3


# -- the run loop's calls -----------------------------------------------------------------------

class SeamPrinter(FakePrinter):
    """The fake printer link with the three seams recorded."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.whole_reports = 0
        self.before = []
        self.refusal = None
        self.answer = None

    def whole_report(self):
        self.whole_reports += 1

    def before_start(self, job, interrupted):
        self.before.append(dict(job))
        return self.refusal

    def start_answer(self, job_id):
        return self.answer


class TestTheRunLoopsCalls(FlowTestCase):
    def setUp(self):
        super().setUp()
        self.printer = SeamPrinter(starts_running=True)

    def test_before_start_is_asked_once_with_the_job_before_the_gate(self):
        order = []
        original = self.relay.start_gate
        self.relay.start_gate = lambda *a: order.append('gate') or original(*a)
        self.printer.before_start = lambda job, interrupted: order.append(('before', job['id']))
        self.run_job()
        assert order == [('before', JOB['id']), 'gate']
        assert self.printer.starts

    def test_a_refusal_ends_the_job_unstarted_with_its_code_and_the_file_removed(self):
        self.printer.refusal = {'code': 'delivery.filament_source_gone',
                                'reason': 'the chosen slot is gone',
                                'detail': 'unit 0 slot 2 not in the report'}
        self.run_job()
        ok, reason, code = self.outcome()
        assert (ok, code) == (False, 'delivery.filament_source_gone')
        assert self.relay.gates == [] and self.printer.starts == []
        assert self.printer.deleted

    def wait_in_which(self, act):
        """The link's wait before the start, which looks every second until it is interrupted,
        with `act` done after three looks."""
        def before_start(job, interrupted):
            for look in range(600):
                if interrupted():
                    return pr.INTERRUPTED
                if look == 3:
                    act()
                self.sleep(1)
        self.printer.before_start = before_start
        began = self.clock.now
        self.run_job(self.loop)
        assert self.clock.now - began <= 5
        assert self.printer.deleted == [SUFFIXED]
        assert self.relay.gates == [] and self.printer.starts == []

    def test_a_cancel_during_the_wait_ends_the_job_cancelled_with_the_file_removed(self):
        self.loop = self.make()
        self.wait_in_which(lambda: self.loop.runs[0].cancel_requested.add(JOB['id']))
        assert self.outcome() == (False, 'cancelled', 'delivery.cancelled')

    def test_a_stop_during_the_wait_removes_the_file_and_leaves_the_job_for_the_next_run(self):
        self.loop = self.make()
        self.wait_in_which(lambda: self.loop.stopping.set())
        assert self.relay.acks == []

    def test_every_whole_report_goes_through_the_link(self):
        self.run_job()
        assert self.printer.whole_reports >= 1

    def test_the_acknowledgement_carries_the_links_start_answer(self):
        sent = []
        self.relay.ack = lambda *a, **kw: sent.append(kw) or True
        self.printer.answer = {'command': 'project_file', 'result': 'SUCCESS', 'reason': ''}
        self.run_job()
        assert sent and sent[-1]['start_answer'] == self.printer.answer

    def test_no_start_answer_leaves_the_acknowledgement_as_before(self):
        sent = []
        self.relay.ack = lambda *a, **kw: sent.append(kw) or True
        self.run_job()
        assert sent and 'start_answer' not in sent[-1]


# -- run --whole-report-seconds -----------------------------------------------------------------

class TestTheOption(RunTestCase):
    def test_run_gives_the_link_300_seconds_unless_told(self):
        self.write_config()
        self.run_run()
        assert FakePrinterLink.instances[-1].kwargs['whole_report_seconds'] == 300
        self.run_run(extra=['--whole-report-seconds', '0.5'])
        assert FakePrinterLink.instances[-1].kwargs['whole_report_seconds'] == 0.5

    def test_the_help_a_person_reads_does_not_show_it(self):
        parser = main_mod.build_parser()
        run = next(action for action in parser._actions
                   if isinstance(action, argparse._SubParsersAction)).choices['run']
        assert '--whole-report-seconds' not in parser.format_help() + run.format_help()
