"""The connector against the simulated printer, over real loopback sockets (`make test-sim`).

The real PrinterLink and the real pinned printer library talk MQTT over TLS and implicit
FTPS to simulator/printer.py; the relay is the connector tests' FakeRelay and the clock is
fake. Every wait is on an event: the library's own message callback says when a status
document has arrived, and the library's MQTT client reconnects after a drop only when the
test lets it (network_fakes.ReconnectGate, installed for every test by this folder's
conftest.py). No test waits on the wall clock. This suite doubles as the upstream check of
the printer library's networking (`make test-upstream` runs it too)."""
import ftplib
import json
import os
import shutil
import socket
import ssl
import struct
import tempfile
import threading
import unittest
from unittest import mock

import pytest

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_relay.relay import PrinterRelay

import joined_steps
from connector_fakes import JOB, SUFFIXED, FakeClock, FakeRelay, ThreadClock
from network_fakes import Arrivals
from simulator import printer as sp
from simulator.printer import SimulatedPrinter, load_scenario, scenario_names

pytestmark = pytest.mark.simulator

CONTENT = bytes(range(256)) * 400            # 100 kB: several FTP blocks


class SimTestCase(unittest.TestCase):
    scenario = 'whole_print'
    access_code = '12345678'

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.sim = SimulatedPrinter(self.scenario, access_code=self.access_code).start()
        self.addCleanup(self.sim.stop)
        self.clock = FakeClock()
        self.wall = FakeClock(1_765_000_000.0)
        self.logged = []
        self.arrivals = Arrivals()
        self.heard = []                      # every payload the connector's hook was given
        self.hearing = threading.Condition()
        self.link = self.connect(self.access_code)

    def hear(self, payload, at):
        """The connector's `on_printer_message` hook: each message as the printer sent it."""
        with self.hearing:
            self.heard.append((payload, at))
            self.hearing.notify_all()

    def wait_to_hear(self, count, what):
        """Wait on the hook until it has been given `count` messages in all."""
        with self.hearing:
            if not self.hearing.wait_for(lambda: len(self.heard) >= count,
                                         self.arrivals.ceiling):
                raise AssertionError(f'{what} never reached the connector\'s hook within '
                                     f'{self.arrivals.ceiling:g} s')

    def connect(self, access_code, ports=None):
        # The gate on whole reports open (`whole_report_seconds` 0): these tests are of the
        # H2S's requests as they were before the gate, which test_connector_whole_report_gate.py
        # and test_simulated_other_models.py hold.
        link = pr.PrinterLink('127.0.0.1', self.sim.serial, access_code,
                              ports=ports or self.sim.ports, clock=self.clock,
                              log=self.logged.append, wall_clock=self.wall,
                              on_printer_message=self.hear, whole_report_seconds=0)
        link.connect()
        self.addCleanup(link.disconnect)
        # PrinterLink's own hook on the library's message callback, which it uses to
        # measure the age of the printer's report.
        self.arrivals.attach(link)
        if access_code == self.sim.access_code and ports is None:
            # The answer to the library's pushall.
            self.wait_until(lambda: bool(link.raw_report()), 'the first status document')
        return link

    def wait_until(self, predicate, what):
        """Wait on the library's message callback until `predicate` holds (Arrivals)."""
        self.arrivals.wait_until(predicate, what)

    def has(self, document):
        report = self.link.raw_report()
        return all(report.get(key) == value for key, value in document.items())

    def step(self):
        """The printer's next status document, waited for until the library has merged
        it into its report."""
        if not self.sim.step():
            return False
        sent = self.sim.published[-1]['print']
        if not self.sim.silent:
            self.wait_until(lambda: self.has(sent), f'status document {sent}')
        return True

    def run_job(self, content=CONTENT, on_sleep=None):
        """Deliver one job. `on_sleep(loop)` runs after each of the connector's waits, once
        the printer has caught up: where a test steps the printer on."""
        holder = {}
        relay = FakeRelay(token='signed')
        relay.content = content
        relay.sync_job = dict(JOB, size=len(content))
        starts = []
        original_start = self.link.start

        def start(name):
            starts.append(name)
            return original_start(name)

        self.link.start = start

        requests = []
        original_request = self.link.request_report

        def request_report():
            printer = self.link._printer
            if printer is not None and printer.mqtt_client_connected():
                requests.append(self.sim.pushalls)      # a request that can arrive
            return original_request()

        self.link.request_report = request_report

        def sleep(seconds):
            """The connector waits: let the printer catch up first (the start command and
            its answer travel asynchronously), then send its next status document."""
            self.clock.sleep(seconds)
            if requests:
                # The connector asked for a whole report: let the request arrive, and the
                # answer too, when the printer gives one.
                before = requests.pop()
                requests.clear()
                self.assertTrue(self.sim.wait_for(lambda: self.sim.pushalls > before))
                if self.sim.answer_pushall and not self.sim.silent:
                    # The status as it is when each message arrives, never as it was: the
                    # answer to the start may follow this one before the test looks.
                    self.wait_until(lambda: self.has(dict(self.sim.status)),
                                    'the answer to the request')
            if starts:
                self.assertTrue(self.sim.wait_for(lambda: len(self.sim.commands) >= len(starts)))
                if self.sim.published:
                    last = self.sim.published[-1]['print']
                    self.wait_until(lambda: self.has(last), 'the answer to the start')
            if on_sleep is not None:
                on_sleep(holder['loop'])

        config = ConnectorConfig(backend_url='https://example.test', pairing_code='7K3MQ9XW',
                              token='signed', path=os.path.join(self.tmp, 'c.toml'))
        loop = rl.RunLoop(config, relay, self.link, clock=self.clock, sleep=sleep,
                          log=self.logged.append, executor=rl.InlineExecutor(),
                          download_dir=self.tmp, rand=lambda: 0.0, instance='sim',
                          save_token=lambda *a: None)
        holder['loop'] = loop
        loop.tick()
        self.assertEqual(len(relay.acks), 1, relay.acks)
        return relay.acks[0][1:], relay.ack_codes[0]


class TestWholePrint(SimTestCase):
    def test_a_whole_print_is_delivered_started_once_and_followed_to_the_end(self):
        (ok, reason), code = self.run_job()
        self.assertEqual((ok, reason, code), (True, None, None))
        self.assertEqual(self.sim.files[SUFFIXED], CONTENT)
        self.assertEqual(self.sim.started, [SUFFIXED])
        command = self.sim.commands[0]
        self.assertEqual((command['param'], command['use_ams']), ('Metadata/plate_1.gcode',
                                                                   False))
        # The printer's stage numbers reach the connector as the printer sent them; what
        # each means is the relay's reading.
        stages = [self.link.raw_report().get('stg_cur')]
        while self.step():
            stages.append(self.link.raw_report().get('stg_cur'))
        snapshot = self.link.snapshot()
        self.assertEqual(snapshot['state'], pr.FINISHED)
        self.assertEqual(snapshot['job_name'], SUFFIXED[:-len('.gcode.3mf')])
        self.assertEqual(stages, [-1, -1, 29, 13, 14, 1, 0, 0, 0, -1])

    def test_the_relay_follows_the_print_to_done_from_the_connectors_snapshots(self):
        relay = PrinterRelay(clock=FakeClock())
        relay.note_connector('7K3MQ9XW')
        relay.store_status('7K3MQ9XW', self.link.snapshot())
        relay.claim_job('7K3MQ9XW', job_id='j8f3a2c1', download_path='/d',
                        filename=JOB['filename'], group_number=None)
        relay.store_status('7K3MQ9XW', self.link.snapshot())
        self.run_job()
        relay.finish_job('7K3MQ9XW', 'j8f3a2c1', ok=True, reason=None)
        while self.step():
            relay.store_status('7K3MQ9XW', self.link.snapshot())
        report = relay.delivery_report('7K3MQ9XW', 'j8f3a2c1')
        self.assertEqual((report['state'], report['percent'], report['total_layers']),
                         ('done', 100, 50))

    def test_the_printers_listing_reports_the_uploaded_size(self):
        self.run_job()
        self.assertEqual(self.link.remote_size(SUFFIXED), len(CONTENT))
        self.assertEqual(self.link.delete(SUFFIXED), (pr.REMOVED, '250 Deleted.'))
        self.assertNotIn(SUFFIXED, self.sim.files)
        self.assertEqual(self.link.delete(SUFFIXED), (pr.NOT_ON_PRINTER, '550 No such file.'))

    def test_any_certificate_is_accepted(self):
        """The connector accepts any certificate the printer presents (the Upstream section
        of README-details.md): the library connects with verification off on both protocols. Pinned
        here so a change upstream is noticed."""
        self.assertEqual(self.link.snapshot()['state'], pr.IDLE)


class TestAWholeDeliveryThroughTheContractsRelay(SimTestCase):
    """The whole delivery, end to end, with nothing faked but the clocks and the front
    server: the connector's real RunLoop, RelayClient and PrinterLink, the real printer
    library over loopback sockets to the simulated printer, and the contract's Relay behind
    the stand-in caller (together/caller.py), reached through an in-process session. The
    connector offers its pairing code, the page types it, the connector collects its token, the
    page sends the sliced file, and the delivery job goes through each stage of a delivery
    to a free printer (waiting for the connector, downloading, uploading, starting, printing,
    with each of the scenario's printer stages) to a finished print, which the page reads
    as `done`. (`waiting_for_printer`, `waiting_for_earlier_print`, `start_not_shown` and
    `waiting_for_person` are stages of a busy, slow or waiting printer, held by the shop
    of faults in tests/test_link_faults.py and tests/test_start_decided.py.)"""
    # Not part of the examples' group id, which tests/secret_guard.py finds in every line.
    access_code = '40917253'

    def test_paired_sent_through_every_stage_to_a_finished_print(self):
        from service_fakes import Clock, Log
        from together.caller import SLICE, USER, StandInCaller
        from together.transport import InProcessSession
        from penguin_delivery_connector.relay_client import RelayClient

        sliced = os.path.join(self.tmp, 'sample_part.gcode.3mf')
        with open(sliced, 'wb') as handle:
            handle.write(CONTENT)
        front = Clock()
        caller = StandInCaller(store_root=os.path.join(self.tmp, 'state'), sliced_path=sliced,
                               clock=front, log=Log())
        caller.relay._started_at = front.now()
        relay = caller.relay
        session = InProcessSession(caller.app)
        base = 'https://relay.test'
        starts = []
        original_start = self.link.start

        def start(name):
            starts.append(name)
            return original_start(name)

        self.link.start = start

        def sleep(seconds):
            """Both clocks move; after the start command, the printer's answer is let in
            before the connector looks again."""
            front.advance(seconds)
            self.clock.sleep(seconds)
            if starts:
                self.assertTrue(self.sim.wait_for(lambda: len(self.sim.commands) >= len(starts)))
                if self.sim.published:
                    last = self.sim.published[-1]['print']
                    self.wait_until(lambda: self.has(last), 'the answer to the start')

        config = ConnectorConfig(backend_url=base, pairing_code='B6MQDN77',
                                 connector_id='d3f8a61c09b27e450',
                                 path=os.path.join(self.tmp, 'c.toml'))
        client = RelayClient(base, session=session)
        # The scenario does not answer the model question: the link is given the model, as
        # `run` gives it the model its settings file holds. The real check of an addition
        # against the simulated printer is test_simulated_pairing.py's; here it answers
        # `applied` as that check does.
        self.link.model = 'H2S'
        # Connected already, in setUp: the run of the printer added connects it no second time.
        self.link.connect = lambda: self.link
        loop = rl.RunLoop(config, client, None, clock=self.clock, sleep=sleep,
                          log=self.logged.append, executor=rl.InlineExecutor(),
                          download_dir=self.tmp, rand=lambda: 0.0, instance='sim',
                          save_token=lambda *a: None,
                          start_printer=lambda _entry: (self.link, None),
                          check_addition=joined_steps.APPLIED_CHECK,
                          addition_executor=rl.InlineExecutor())

        def tick(seconds):
            sleep(seconds)
            relay.tick()
            loop.tick()

        # The job runs inside the loop's tick (InlineExecutor). With a real
        # printer the fetch and the upload take time, while the loop's own thread syncs the
        # job's stage; here each takes one second of both clocks, during which the loop
        # ticks once, as that thread would.
        during = {'depth': 0}

        def one_second_of_the_loop():
            if during['depth']:
                return
            during['depth'] += 1
            try:
                tick(1)
            finally:
                during['depth'] -= 1

        fetch = session.get

        def slow_fetch(url, **kwargs):
            if '/printer/download/' in url:
                one_second_of_the_loop()
            return fetch(url, **kwargs)

        session.get = slow_fetch
        upload = self.link.upload

        def slow_upload(*args, **kwargs):
            one_second_of_the_loop()
            return upload(*args, **kwargs)

        self.link.upload = slow_upload

        # Pairing: offered, typed on the page, collected, the first sync; then the printer
        # added on the page, handed out, checked and listed.
        loop.tick()
        self.assertEqual(relay.pair_connector(USER, 'b6mq-dn77', 'Shop').status, 201)
        tick(30)
        self.assertTrue(client.token)
        tick(1)
        values = {'serial': self.sim.serial, 'access_code': self.access_code,
                  'address': '127.0.0.1'}
        self.assertEqual(relay.add_printer(USER, 'd3f8a61c09b27e450', 'Shop H2S', values,
                                           joined_steps.ADDITION).status, 202)
        for _ in range(15):
            tick(1)
            if relay.printer(USER).body['printer']['state'] == 'free':
                break
        printer = relay.printer(USER).body['printer']
        self.assertEqual((printer['state'], printer['name']), ('free', 'Shop H2S'))
        # The printer's word fresh on the fake clock before the send, as the printer's own
        # reports keep it on a real one. The pairing's thirty seconds of the fake clock pass
        # in no real time, so its last report reads as old; without this the job would wait
        # for a fresh one, advancing the fake clocks a poll at a time until the printer's
        # answer arrived on the library's thread, and the relay, hearing no sync from the
        # inline job meanwhile, would mark the delivery job stale (an extra report, at an
        # elapsed time that depended on that thread).
        self.link.request_report()
        self.wait_until(lambda: rl.PrinterRun._fresh(self.link.snapshot()),
                        "the printer's fresh report before the send")

        # The send, followed as a page's stream follows it.
        answer = relay.send(USER, caller.sliced.sliced_file())
        self.assertEqual(answer.status, 202)
        delivery = answer.body['delivery']['id']
        reports = []
        subscription = relay.subscribe(USER, delivery, reports.append)
        reports.insert(0, subscription.first)
        tick(5)                                  # collected, fetched, uploaded, started
        remote = f'sample_part-{delivery}.gcode.3mf'
        self.assertIn(remote, self.sim.files, self.logged)
        self.assertEqual(self.sim.files[remote], CONTENT)
        self.assertEqual(self.sim.started, [remote])
        self.assertEqual(len(self.sim.commands), 1)
        while self.step():
            tick(10)                             # a printing connector syncs every 10 s
        stages = [(r['state'], r['stage']) for r in reports if r is not None]
        self.assertEqual(stages[:5], [('queued', 'waiting_for_connector'),
                                      ('running', 'waiting_for_connector'),
                                      ('running', 'downloading'),
                                      ('running', 'uploading'),
                                      ('running', 'starting')])
        self.assertEqual(stages[-1][0], 'done')
        # Each of the scenario's printer stages and figures reached the page in order: the
        # stages of the preparation under the delivery job's stage `preparing`, with the
        # figures from the first of them (0 percent at first), then `printing`.
        followed = [(r['stage'], r['printer_stage'], r.get('percent')) for r in reports
                    if r is not None and r['state'] == 'running'
                    and r['stage'] in ('preparing', 'printing') and r.get('printer_stage')]
        self.assertEqual([(stage, printer_stage) for stage, printer_stage, _ in followed][:5],
                         [('preparing', 'preparing_chamber'), ('preparing', 'homing'),
                          ('preparing', 'cleaning_nozzle'), ('preparing', 'leveling_bed'),
                          ('printing', 'printing')])
        self.assertEqual(followed[0][2], 0)
        self.assertEqual([percent for stage, _, percent in followed if stage == 'printing'],
                         [27, 50, 75])
        final = relay.delivery(USER, delivery).body['progress']
        self.assertEqual((final['state'], final['percent']), ('done', 100))
        self.assertEqual(final['sliced_file_kept']['slice'], SLICE)
        self.assertEqual([r['sequence'] for r in reports if r is not None],
                         sorted(r['sequence'] for r in reports if r is not None))
        mine = relay.mine(USER).body
        self.assertEqual((mine['live'], mine['last_print']['id']), (None, delivery))
        self.assertEqual(relay.printer(USER).body['printer']['state'], 'free')


class TestUploadFaults(SimTestCase):
    scenario = 'upload_426'

    def test_the_426_after_a_whole_file_is_a_success_with_no_error_in_the_log(self):
        (ok, _reason), _code = self.run_job()
        self.assertTrue(ok)
        self.assertEqual([line for line in self.logged if 'error' in line.lower()
                          or 'failed' in line.lower()], [])
        self.assertTrue(any('that is harmless' in line for line in self.logged))


class TestUploadCut(SimTestCase):
    scenario = 'upload_cut'

    def test_a_cut_upload_is_retried_then_fails_and_is_never_started(self):
        (ok, reason), code = self.run_job()
        self.assertEqual((ok, code), (False, 'delivery.upload_failed'))
        self.assertEqual(self.sim.started, [])
        self.assertNotIn(SUFFIXED, self.sim.files)               # the partial file removed


class TestUploadShort(SimTestCase):
    scenario = 'upload_short'

    def test_a_226_for_a_short_file_is_caught_by_the_printers_listing(self):
        (ok, reason), code = self.run_job()
        self.assertEqual(code, 'delivery.upload_failed')
        self.assertEqual(reason, f'the printer has {len(CONTENT) - 10} of {len(CONTENT)} bytes')
        self.assertEqual(self.sim.started, [])


class TestUploadRefused(SimTestCase):
    scenario = 'upload_refused'

    def test_a_refused_upload_fails_as_an_upload_failure(self):
        (ok, reason), code = self.run_job()
        self.assertEqual((ok, code), (False, 'delivery.upload_failed'))
        self.assertEqual(self.sim.started, [])

    def test_a_file_that_never_arrived_is_said_so_from_the_printers_answer(self):
        """Review 6, defect 6, and delivery review 2, defects 1 and 2, through the real
        library: the delete is sent, the printer answers "550 No such file", the library's
        failure line for it is kept off the connector's log, and the log says the file was not
        on the printer, not that it was removed."""
        self.run_job()
        self.assertTrue(any(f'{SUFFIXED} was not on the printer' in line
                            for line in self.logged), self.logged)
        self.assertEqual([line for line in self.logged
                          if '550' in line or f'removed {SUFFIXED}' in line
                          or 'could not confirm' in line], [])


class TestStartIgnored(SimTestCase):
    scenario = 'start_ignored'

    def test_a_start_the_printer_ignores_times_out_after_one_start(self):
        (ok, _reason), code = self.run_job()
        self.assertEqual(code, 'delivery.start_timeout')
        self.assertEqual(len(self.sim.commands), 1)


class TestOtherFile(SimTestCase):
    scenario = 'other_file'

    def test_the_printer_starting_another_file_is_reported_by_name(self):
        (ok, reason), code = self.run_job()
        self.assertEqual(code, 'delivery.start_other_file')
        self.assertEqual(reason, 'the printer started someone_elses_part instead')


class TestErrorMidPrint(SimTestCase):
    scenario = 'error_mid_print'

    def test_an_error_that_clears_then_one_that_ends_the_print(self):
        self.assertTrue(self.run_job()[0][0])
        # The class is the main state's; the codes reach the connector as the printer sent
        # them, for the relay to read.
        seen = []
        while self.step():
            report = self.link.raw_report()
            seen.append((self.link.snapshot()['state'], report.get('print_error'),
                         report.get('hms')))
        self.assertEqual(seen[0], (pr.RUNNING, 0, [{'attr': 0x03000100, 'code': 0x00040001}]))
        self.assertEqual(seen[1], (pr.RUNNING, 0, []))                      # cleared
        self.assertEqual(seen[-1], (pr.ERROR, 0x07008011, []))

    def test_a_status_document_that_is_not_json_does_not_stop_the_stream(self):
        self.run_job()
        self.sim.publish(raw=b'this is not json')
        self.sim.publish({'mc_percent': 33})
        # The document after the garbage still arrives, so the library's network thread
        # survived it (a stream that stopped would time out here).
        self.wait_until(lambda: self.link.raw_report().get('mc_percent') == 33,
                        'the document after the garbage')
        self.assertEqual(self.link.snapshot()['state'], pr.RUNNING)

    def test_a_silent_stream_shows_its_age_while_the_socket_stays_open(self):
        self.run_job()
        self.sim.silent = True
        before = self.link.snapshot()['report_age_s']
        self.clock.advance(90)
        self.sim.step()                      # sent nowhere
        snapshot = self.link.snapshot()
        self.assertEqual(snapshot['report_age_s'], before + 90)
        self.assertNotEqual(snapshot['state'], pr.UNREACHABLE)


class TestReconnect(SimTestCase):
    def test_a_reconnect_with_no_new_document_keeps_the_old_age(self):
        """Defect 4: the printer drops the MQTT connection mid-print for five minutes and
        comes back saying nothing. The library keeps its last document; the snapshot shows
        it with its true age, never as fresh."""
        self.run_job()
        self.step()                                       # a document mid-print
        before = self.link.snapshot()
        self.assertEqual((before['state'], before['report_age_s']), (pr.RUNNING, 0))
        logins = len(self.sim.logins)
        pushalls = self.sim.pushalls
        self.sim.answer_pushall = False
        self.sim.drop_mqtt()
        self.reconnects.wait_for_pending(1)              # the library noticed the drop
        self.assertEqual(len(self.sim.logins), logins)   # and has not come back on its own
        self.clock.advance(300)                          # five minutes off the network
        self.reconnects.release()                        # then it reconnects: the printer
        self.assertTrue(self.sim.wait_for(lambda: len(self.sim.logins) > logins   # hears its
                                          and self.sim.pushalls > pushalls))      # pushall
        # paho marks itself connected before its on_connect sends the pushall.
        self.assertTrue(self.link._printer.mqtt_client_connected())
        self.assertEqual(self.reconnects.reconnects, 1)
        after = self.link.snapshot()
        self.assertEqual(after['state'], pr.RUNNING)
        self.assertEqual(after['percent'], before['percent'])     # the old figure ...
        self.assertGreaterEqual(after['report_age_s'], 300)       # ... with its old age


class TestTls12(SimTestCase):
    scenario = 'tls12'

    def test_a_whole_job_is_delivered_over_tls_1_2(self):
        content = os.urandom(1024 * 1024)
        (ok, _reason), code = self.run_job(content)
        self.assertEqual((ok, code), (True, None))
        self.assertEqual(self.sim.files[SUFFIXED], content)
        self.assertEqual(self.sim.started, [SUFFIXED])
        # The version of the upload's own data connection, kept for telemetry.
        self.assertEqual(self.link.upload_tls_version, 'TLSv1.2')


class TestTls13(SimTestCase):
    scenario = 'tls13'

    def test_a_whole_job_is_delivered_over_tls_1_3(self):
        """Defect 5: under TLS 1.3 the library once lost the end of an upload. With its
        `unwrap` option the whole file arrives; the size check stays the guard."""
        for _ in range(4):
            content = os.urandom(1024 * 1024)
            self.sim.files.clear()
            self.sim.started.clear()
            (ok, _reason), code = self.run_job(content)
            self.assertEqual((ok, code), (True, None))
            self.assertEqual(self.sim.files[SUFFIXED], content)
            self.assertEqual(self.sim.started, [SUFFIXED])
            self.assertEqual(self.link.upload_tls_version, 'TLSv1.3')
            # Whole the first time: no upload was retried after a short listing.
            self.assertEqual([line for line in self.logged if 'did not work' in line], [])
            self.sim.status = dict(self.sim.scenario['idle'])
            self.sim.publish(dict(self.sim.scenario['idle']))
            self.wait_until(lambda: self.link.snapshot()['state'] == pr.IDLE, 'idle again')


class TestATlsCloseLeftUnanswered(SimTestCase):
    """A P1P, Fri 2027-01-01: about 60 s passed after the last byte of an upload, believed the
    wait for the printer's TLS close. With the limit away, a wait for it never ends."""
    scenario = 'tls13'

    def test_the_upload_goes_on_to_the_printers_answer(self):
        self.sim.scenario = {**self.sim.scenario, 'upload': {'close_unanswered': True}}
        path = os.path.join(self.tmp, 'large.gcode.3mf')
        content = os.urandom(2 * 1024 * 1024)
        with open(path, 'wb') as fh:
            fh.write(content)
        opened, open_at_the_answer = [], []
        voidresp = ftplib.FTP.voidresp

        def answer(ftps):
            if opened:
                open_at_the_answer.append(opened[0].fileno() != -1)
            return voidresp(ftps)

        class Followed(pr._DataConnection):
            def opened(self, conn):
                opened.append(conn)
                super().opened(conn)

        with mock.patch.object(pr, 'UPLOAD_SOCKET_TIMEOUT', None), \
                mock.patch.object(pr, '_DataConnection', Followed), \
                mock.patch.object(ftplib.FTP, 'voidresp', answer):
            note = self.link.upload(path, SUFFIXED)
        # Closed any earlier, a session ticket still on its way makes the close a reset.
        self.assertEqual((open_at_the_answer[0], opened[0].fileno()), (True, -1))
        self.assertEqual(note, f'the printer has all {len(content)} bytes')
        self.assertEqual(self.sim.files[SUFFIXED], content)
        self.assertEqual(list(self.link.upload_spent),
                         ['send_ms', 'close_ms', 'answer_ms', 'listing_ms'])


class TestIdleWithAStageCodeLeftOrUnknown(SimTestCase):
    """Round 3, defect 1: IDLE is no print whatever the stage code says."""
    scenario = 'idle_stage_minus_one'

    def test_an_idle_printer_reporting_stage_minus_one_takes_the_print(self):
        before = self.link.snapshot()
        # The connector reads the main state alone; the stage goes on to the relay as sent.
        self.assertEqual((before['state'], before['unrecognised']), (pr.IDLE, None))
        self.assertEqual(before['printer_report']['stg_cur'], -1)
        (ok, reason), code = self.run_job()
        self.assertEqual((ok, reason, code), (True, None, None))
        self.assertEqual(self.sim.started, [SUFFIXED])


class TestIdleWithAStageLeftOver(SimTestCase):
    scenario = 'idle_stage_left_over'

    def test_an_idle_printer_still_showing_a_pause_stage_takes_the_print(self):
        self.assertEqual(self.link.snapshot()['state'], pr.IDLE)
        (ok, reason), code = self.run_job()
        self.assertEqual((ok, reason, code), (True, None, None))
        self.assertEqual(self.sim.started, [SUFFIXED])

    def test_an_idle_printer_with_a_stage_no_table_knows_takes_the_print(self):
        self.sim.publish({'stg_cur': 99})
        self.wait_until(lambda: self.link.raw_report().get('stg_cur') == 99, 'stage 99')
        self.assertEqual(self.link.snapshot()['state'], pr.IDLE)
        (ok, reason), code = self.run_job()
        self.assertEqual((ok, reason, code), (True, None, None))


class TestQuietWhileBusy(SimTestCase):
    """Round 3, defect 3: the connector holds an old idle document while someone prints at
    the printer. It asks for a whole report before going on, and the answer refuses."""
    scenario = 'quiet_while_busy'

    def test_a_stale_idle_document_is_never_trusted_for_the_start(self):
        self.sim.silent = True
        self.sim.publish(dict(self.sim.scenario['walk_up']))        # heard by nobody
        self.clock.advance(rl.FRESH_REPORT_SECONDS + 45)
        stale = self.link.snapshot()
        self.assertEqual(stale['state'], pr.IDLE)
        self.assertGreater(stale['report_age_s'], rl.FRESH_REPORT_SECONDS)
        self.sim.silent = False                    # it answers a request, nothing more
        (ok, reason), code = self.run_job()
        self.assertEqual((ok, code), (False, 'delivery.printer_busy_at_start'))
        self.assertIn('walk_up_part', reason)
        self.assertEqual((self.sim.started, self.sim.files), ([], {}))
        self.assertGreaterEqual(self.sim.pushalls, 2)               # connect, and the ask

    def test_a_printer_that_answers_nothing_is_never_started(self):
        self.sim.silent = True
        self.clock.advance(rl.FRESH_REPORT_SECONDS + 45)
        (ok, reason), code = self.run_job()
        self.assertEqual((ok, code), (False, 'delivery.printer_unreachable_at_start'))
        self.assertEqual(self.sim.started, [])


class TestNoMainState(SimTestCase):
    """Review 4, defect 1: documents with figures and a name but no main state, even the
    answer to a request for a whole report, during someone else's print."""
    scenario = 'no_main_state'

    def test_a_picture_with_no_main_state_is_never_free(self):
        snapshot = self.link.snapshot()
        self.assertEqual((snapshot['state'], snapshot['whole']),
                         (pr.UNRECOGNISED_STATE, False))
        (ok, _reason), code = self.run_job()
        self.assertEqual((ok, code), (False, 'delivery.printer_unreachable_at_start'))
        self.assertEqual((self.sim.started, self.sim.files), ([], {}))
        self.assertGreaterEqual(self.sim.pushalls, 2)               # connect, and the asks


class TestLeftOverFinish(SimTestCase):
    """Review 4, defect 2: our name under the previous print's FINISH just after the start
    command is not the end of this print."""
    scenario = 'left_over_finish'

    def test_a_left_over_finish_with_our_name_waits_for_the_print(self):
        stepped = []

        def on_sleep(loop):
            if self.sim.started and len(stepped) < 5:
                stepped.append(loop.job_progress)
                if len(stepped) == 5:
                    self.step()                                     # PREPARE, ours

        (ok, reason), code = self.run_job(on_sleep=on_sleep)
        self.assertEqual((ok, reason, code), (True, None, None))
        self.assertEqual(len(stepped), 5)       # it waited through the left-over FINISH
        self.assertEqual(self.link.snapshot()['state'], pr.RUNNING)
        self.assertEqual(self.sim.started, [SUFFIXED])

    def test_a_left_over_finish_that_stays_is_a_start_not_shown_never_done(self):
        (ok, _reason), code = self.run_job()
        self.assertEqual((ok, code), (False, 'delivery.start_timeout'))
        self.assertEqual(len(self.sim.commands), 1)


class TestSlowStart(SimTestCase):
    """Review 4, defect 4: a printer that shows the print 90 s after accepting it."""
    scenario = 'slow_start'

    def test_a_slow_printer_gets_a_non_final_stage_then_the_print_is_followed(self):
        seen = []

        def on_sleep(loop):
            if not self.sim.started or shown:
                return
            seen.append((loop.job_progress or {}).get('stage'))
            if self.clock.now - started[0] >= 90:
                shown.append(self.step())                           # PREPARE, ours

        started = [self.clock.now]
        shown = []
        (ok, reason), code = self.run_job(on_sleep=on_sleep)
        self.assertEqual((ok, reason, code), (True, None, None))
        self.assertIn('start_not_shown', seen)
        self.assertEqual(seen[0], 'starting')
        self.assertEqual(len(self.sim.commands), 1)


def test_the_simulated_printer_runs_on_its_own_and_plays_a_print(tmp_path):
    """`python -m simulator` (review 4, defect 5): it says where it listens and what to
    give `pair`, a hand-run connector's PrinterLink reaches it, and a start command plays
    the scenario's print one document per step.

    Its rounds run on a fake clock (connector_fakes.ThreadClock): each round the test waits
    for the simulator to reach its wait, moves the clock one step on, and waits for the
    document that round sent, if any, to reach the link, so each document is played and
    received in turn with no wall-clock time between them."""
    import io
    from simulator import __main__ as sim_main

    out = io.StringIO()
    clock = ThreadClock()
    stop = clock.event()
    ready = threading.Event()
    holder = {}
    step_seconds = 3.0

    def on_ready(printer):
        holder['printer'] = printer
        ready.set()

    thread = threading.Thread(target=sim_main.run, args=('whole_print',),
                              kwargs={'mqtt_port': 0, 'ftps_port': 0,
                                      'step_seconds': step_seconds, 'out': out, 'stop': stop,
                                      'ready': on_ready, 'clock': clock,
                                      'keep_files': str(tmp_path / 'kept')},
                              daemon=True)
    thread.start()
    try:
        assert ready.wait()
        sim = holder['printer']
        link = pr.PrinterLink('127.0.0.1', sim.serial, sim.access_code, ports=sim.ports,
                              clock=clock, whole_report_seconds=0)   # the gate open
        arrivals = Arrivals()
        arrivals.attach(link)
        link.connect()
        try:
            assert sim.wait_for(lambda: bool(sim.logins))
            arrivals.wait_until(lambda: bool(link.raw_report()), 'the first status document')
            path = tmp_path / SUFFIXED
            path.write_bytes(CONTENT)
            link.upload(str(path), SUFFIXED)
            assert link.start(SUFFIXED)
            # The printer answers the start at once, with the print's first document.
            arrivals.wait_until(lambda: link.raw_report().get('gcode_state') == 'PREPARE',
                                'the answer to the start')
            rounds = 0
            while link.raw_report().get('gcode_state') != 'FINISH':
                rounds += 1
                assert rounds <= len(sim.scenario['print']) + 3, 'the print never finished'
                clock.wait_for_waiters(1)                       # the simulator waits ...
                published = len(sim.published)
                clock.advance(step_seconds)                     # ... a step passes ...
                clock.wait_for_waiters(1)                       # ... its round is done
                if len(sim.published) > published:              # and what it sent arrives
                    sent = sim.published[-1]['print']
                    arrivals.wait_until(
                        lambda: all(link.raw_report().get(k) == v for k, v in sent.items()),
                        f'status document {sent}')
        finally:
            link.disconnect()
    finally:
        stop.set()
        thread.join()
    assert not thread.is_alive()
    text = out.getvalue()
    assert f'MQTT {sim.mqtt_port}, FTPS {sim.ftps_port}' in text
    assert 'access code 12345678' in text
    # The address to type on the page carries its ports (the simulated printer's form,
    # taken by a printer connector of a PenguinSlicer that is not hosted).
    assert f'IP address 127.0.0.1:{sim.mqtt_port},{sim.ftps_port}' in text
    assert '--printer-ports' not in text
    assert f'received {SUFFIXED}' in text and '"gcode_state": "FINISH"' in text
    assert text.rstrip().endswith('stopped')
    # --keep-files: the file the printer received, whole, for the joined suite to compare.
    assert (tmp_path / 'kept' / SUFFIXED).read_bytes() == CONTENT


def test_the_simulator_prints_each_message_as_json():
    """`python -m simulator` prints each message it sends as the JSON it sent, whole, with
    every top-level key; bytes that are not JSON as they were sent."""
    import io
    from simulator import __main__ as sim_main

    out = io.StringIO()
    stop = threading.Event()
    message = {'print': {'gcode_state': 'RUNNING', 'stg_cur': 14},
               'info': {'command': 'get_version', 'module': []}}

    def on_ready(printer):
        printer.publish_message(message)
        printer.publish_message(b'not json at all')
        stop.set()                           # the run ends at its first round

    assert sim_main.run('whole_print', mqtt_port=0, ftps_port=0, step_seconds=3.0, out=out,
                        stop=stop, ready=on_ready) == 0
    lines = [line.split('  ', 1)[1] for line in out.getvalue().splitlines()
             if line.split('  ', 1)[1].startswith('message: ')]
    assert lines == ['message: ' + json.dumps(message), 'message: not json at all']
    assert json.loads(lines[0][len('message: '):]) == message


def test_a_scenario_with_an_unknown_way_of_reporting_is_refused():
    with pytest.raises(ValueError, match="'reports'.*'sometimes'"):
        SimulatedPrinter({'idle': {}, 'reports': 'sometimes'})


class TestWholeMessages(SimTestCase):
    """The simulated printer sends whole messages, any top-level keys, as given."""

    def test_a_whole_message_with_other_top_level_keys_reaches_the_connectors_hook_as_sent(self):
        before = len(self.heard)
        message = {'print': {'mc_percent': 33, 'command': 'push_status'},
                   'info': {'command': 'get_version', 'module': [{'name': 'ota'}]},
                   'system': {'command': 'ledctrl', 'led_node': 'chamber_light'}}
        self.sim.publish_message(message)
        self.sim.publish_message(b'\xff not json')
        self.wait_to_hear(before + 2, 'the two messages')
        (whole, at), (raw, _at) = self.heard[before:before + 2]
        self.assertEqual(json.loads(whole), message)
        self.assertEqual(whole, json.dumps(message).encode())
        self.assertEqual(at, self.wall.now)
        self.assertEqual(raw, b'\xff not json')
        # Its print part is merged into what a request for the whole status is answered with.
        self.assertEqual(self.sim.status['mc_percent'], 33)
        self.assertEqual(self.sim.published[-2:], [message, b'\xff not json'])

    def test_by_default_every_message_is_the_whole_status(self):
        before = len(self.heard)
        self.sim.publish({'stg_cur': 7})
        self.wait_to_hear(before + 1, 'the status document')
        sent = json.loads(self.heard[before][0])
        self.assertEqual(sent, {'print': {**self.sim.scenario['idle'], 'stg_cur': 7}})


class TestReportsChanges(SimTestCase):
    """`reports: changes`: the whole status only in answer to the request for it, which the
    printer library sends at each connection; after that only the keys that changed."""
    scenario = {**load_scenario('whole_print'), 'reports': 'changes'}

    def test_with_reports_changes_the_whole_status_is_sent_only_when_asked_for(self):
        idle = self.scenario['idle']
        self.wait_to_hear(1, 'the answer to the request at the connection')
        # Marked as a printer of changes marks them (msg 0 whole, msg 1 a change; believed).
        self.assertEqual(json.loads(self.heard[0][0]),
                         {'print': {**idle, 'command': 'push_status', 'msg': 0}})
        before = len(self.heard)
        self.sim.publish({'stg_cur': 7, 'mc_percent': idle['mc_percent']})
        self.wait_to_hear(before + 1, 'the change')
        self.assertEqual(json.loads(self.heard[before][0]),
                         {'print': {'command': 'push_status', 'msg': 1, 'stg_cur': 7}})
        self.wait_until(lambda: self.link.raw_report().get('stg_cur') == 7, 'the change merged')
        # The whole report heard at the connection is kept: every idle key is still there.
        report = self.link.raw_report()
        self.assertEqual({key: report.get(key) for key in idle}, {**idle, 'stg_cur': 7})
        self.assertGreaterEqual(self.sim.pushalls, 1)


def test_a_file_received_again_under_the_same_name_is_told_and_kept_again():
    """A retry after a short upload sends the same name again: the kept copy is the last
    file received, not the first."""
    from simulator.__main__ import newly_received

    seen = {}
    first, second = b'short', b'whole file'
    assert newly_received({'a.3mf': first}, seen) == ['a.3mf']
    assert newly_received({'a.3mf': first}, seen) == []
    assert newly_received({'a.3mf': second, 'b.3mf': first}, seen) == ['a.3mf', 'b.3mf']
    assert seen == {'a.3mf': second, 'b.3mf': first}


class TestStoppedAtPrinter(SimTestCase):
    scenario = 'stopped_at_printer'

    def test_a_pause_a_resume_and_a_stop_at_the_printer(self):
        self.run_job()
        states, reports = [], []
        while self.step():
            states.append(self.link.snapshot()['state'])
            reports.append(self.link.raw_report())
        self.assertEqual(states, [pr.PAUSED, pr.RUNNING, pr.ERROR, pr.ERROR, pr.ERROR])
        self.assertEqual(reports[0]['stg_cur'], 16)
        # As seen: FAILED first with no code, the cancelling code a few seconds after.
        self.assertEqual([r['print_error'] for r in reports[2:]], [0, 0, 0x0300400C])


class TestPausedWhilePreparing(SimTestCase):
    """The second print of Sat 2026-12-05 as the simulated printer plays it: what reaches the
    connector's snapshot and the printer's report, message by message."""
    scenario = 'paused_while_preparing'

    def test_a_pause_on_a_fault_a_resume_a_second_pause_and_a_stop_at_the_screen(self):
        self.run_job()
        seen = [(self.link.snapshot()['state'], self.link.raw_report().get('print_error'))]
        while self.step():
            seen.append((self.link.snapshot()['state'],
                         self.link._merged.print.get('print_error')))
        self.assertEqual([state for state, _ in seen], [
            pr.RUNNING, pr.PAUSED, pr.PAUSED, pr.PAUSED, pr.RUNNING, pr.PAUSED, pr.PAUSED,
            pr.PAUSED, pr.ERROR, pr.ERROR, pr.ERROR])
        self.assertEqual([code for _, code in seen], [
            0, 0x05008086, 0x05008086, 0x05008086, 0, 0x0500808C, 0x0500808C, 0x0500808C, 0,
            0, 0x0300400C])
        # The screen's own stop was echoed, but it answered no stop of this connector's.
        self.assertEqual(self.link.stop_answers(), (None, []))
        # The answers to the screen's commands are no part of the printer's status.
        self.assertNotIn('result', self.sim.status)


class TestLostMidPrint(SimTestCase):
    scenario = 'lost_mid_print'

    def test_a_print_lost_partway_comes_back_idle_naming_no_file(self):
        self.run_job()
        states = []
        while self.step():
            states.append(self.link.snapshot())
        # The first document is the start's, played by run_job.
        self.assertEqual([s['state'] for s in states], [pr.RUNNING, pr.IDLE])
        self.assertEqual(states[0]['percent'], 24)
        self.assertFalse(states[-1].get('job_name'))


class FollowedByTheRelay(SimTestCase):
    """Round 2, defect 1: the connector's snapshots of a print, one per status document, fed
    to the relay. A wait for a person is never an end.

    What these hold is what the simulated printer and the real library carry: the
    scenario's fields reach the connector's report as the printer sent them, and the
    relay follows the main state to its end. What a stage number or a fault code means
    (its words, the printer's message, which fault counts) is the relay's reading of the
    printer's report, tested once in the relay's own suite on these scenarios' values."""

    def follow(self):
        # An end is read at once: its hold for a late cancelling code is the relay's own
        # suite's (test_relay_end_settle.py).
        relay = PrinterRelay(clock=FakeClock(), end_settle_s=0)
        code = '7K3MQ9XW'
        relay.note_connector(code)
        relay.store_status(code, self.link.snapshot())
        relay.claim_job(code, job_id='j8f3a2c1', download_path='/d',
                        filename=JOB['filename'], group_number=None)
        relay.store_status(code, self.link.snapshot())
        (ok, _reason), _code = self.run_job()
        self.assertTrue(ok)
        relay.finish_job(code, 'j8f3a2c1', ok=True, reason=None)
        reports, self.printer_reports = [], []
        while self.step():
            relay.store_status(code, self.link.snapshot())
            reports.append(relay.delivery_report(code, 'j8f3a2c1'))
            self.printer_reports.append(self.link.raw_report())
        return reports

    def assert_waits_then_finishes(self, **at_the_wait):
        """A pause is a wait for a person, the print resumes and ends done; at the pause
        the connector's report carries `at_the_wait` as the printer sent it."""
        reports = self.follow()
        stages = [(r['state'], r['stage']) for r in reports]
        self.assertIn(('running', 'waiting_for_person'), stages)
        paused = [p for p in self.printer_reports if p.get('gcode_state') == 'PAUSE']
        self.assertTrue(paused)
        self.assertEqual({key: paused[0].get(key) for key in at_the_wait}, at_the_wait)
        after = stages[stages.index(('running', 'waiting_for_person')):]
        self.assertIn(('running', 'printing'), after)       # it resumed
        self.assertEqual(reports[-1]['state'], 'done')


class TestPauseAndResume(FollowedByTheRelay):
    scenario = 'pause_resume'

    def test_a_pause_at_the_printer_is_a_wait_and_the_print_ends_done(self):
        self.assert_waits_then_finishes(stg_cur=16)


class TestAnErrorThatClears(FollowedByTheRelay):
    scenario = 'error_clears'

    def test_an_error_code_and_a_serious_entry_that_clear_end_done(self):
        reports = self.follow()
        self.assertEqual(reports[-1]['state'], 'done')
        self.assertEqual([p.get('print_error') for p in self.printer_reports][:2],
                         [0x07008011, 0])
        self.assertIn([{'attr': 0x07008000, 'code': 0x00020001}],
                      [p.get('hms') for p in self.printer_reports])


class TestFilamentRunout(FollowedByTheRelay):
    scenario = 'filament_runout'

    def test_out_of_filament_is_a_wait_with_its_code_and_the_print_ends_done(self):
        self.assert_waits_then_finishes(stg_cur=6, print_error=0x07008011)


class TestCoverOpen(FollowedByTheRelay):
    scenario = 'cover_open'

    def test_an_open_door_is_a_wait_with_its_code_and_the_print_ends_done(self):
        # 0x03008042, "Task paused because the door or top cover is open." in Orca's
        # table for the H2S; 0x0500400E there is "Printing was cancelled.", a stop.
        self.assert_waits_then_finishes(stg_cur=17, print_error=0x03008042)


class TestPlateNotInPlace(FollowedByTheRelay):
    scenario = 'plate_not_in_place'

    def test_a_pause_while_homing_with_no_plate_is_a_wait_with_its_code_and_ends_done(self):
        self.assert_waits_then_finishes(stg_cur=13, print_error=0x05008061)
        # Homing, then the pause: the printer sent no stage but homing (and idle) before it.
        sent = [m['print'] for m in self.sim.published]
        pause = [m.get('gcode_state') for m in sent].index('PAUSE')
        self.assertEqual({m.get('stg_cur') for m in sent[:pause]}, {255, 13})


class TestAnErrorThatEndsThePrint(FollowedByTheRelay):
    scenario = 'error_mid_print'

    def test_the_printers_failed_state_ends_the_job_failed_with_its_code(self):
        reports = self.follow()
        self.assertEqual(reports[-1]['state'], 'failed')
        self.assertEqual(reports[-1]['error']['code'], 'delivery.print_failed')
        self.assertEqual(self.printer_reports[-1]['print_error'], 0x07008011)
        # The informational entry before it never made the printer wait.
        self.assertNotIn('waiting_for_person', [r['stage'] for r in reports])


class TestLeftOverFigures(FollowedByTheRelay):
    """A print started from the finished state of the one before: the printer's first
    answer still carries the previous print's figures. Which figures are this print's is
    the relay's rule; here, that the scenario plays them through the real library in the
    order seen, and the print is followed to its own end."""
    scenario = 'left_over_figures'

    def test_the_previous_prints_figures_reach_the_connector_first_and_the_print_ends_done(self):
        idle = self.link.raw_report()
        self.assertEqual((idle['gcode_state'], idle['layer_num'], idle['total_layer_num']),
                         ('FINISH', 59, 59))
        reports = self.follow()
        figures = [(p.get('stg_cur'), p.get('layer_num'), p.get('total_layer_num'),
                    p.get('mc_remaining_time')) for p in self.printer_reports]
        # (The first answer, running at once with 59 of 59, 0 minutes and stage -1, is
        # the answer to the start, read while the job starts: the test below.)
        self.assertEqual(figures[0], (2, 0, 59, 18))                # 0 under the old count
        self.assertEqual(figures[2], (0, 1, 42, 16))                # this print's own
        self.assertEqual((reports[-1]['state'], reports[-1]['total_layers']), ('done', 42))

    def test_the_printers_answer_to_the_start_is_running_with_the_previous_prints_figures(self):
        self.run_job()
        answer = self.link.raw_report()
        self.assertEqual({key: answer[key] for key in ('gcode_state', 'stg_cur', 'layer_num',
                                                       'total_layer_num', 'mc_remaining_time')},
                         {'gcode_state': 'RUNNING', 'stg_cur': -1, 'layer_num': 59,
                          'total_layer_num': 59, 'mc_remaining_time': 0})
        self.assertEqual(self.link.snapshot()['state'], pr.RUNNING)


class TestAccessAndAddress(SimTestCase):
    def test_the_wrong_access_code_reads_as_unreachable_and_the_job_says_so(self):
        self.link.disconnect()
        link = self.connect('00000000')
        self.link = link
        self.assertTrue(self.sim.wait_for(lambda: ('mqtt', False) in self.sim.logins))
        self.assertEqual(link.snapshot()['state'], pr.UNREACHABLE)
        (ok, reason), code = self.run_job()
        self.assertEqual(code, 'delivery.printer_unreachable_at_start')
        self.assertEqual(self.sim.files, {})

    def test_a_printer_at_a_new_address_reads_as_unreachable(self):
        closed = SimulatedPrinter('whole_print').start()
        ports = closed.ports
        closed.stop()
        link = self.connect(self.access_code, ports=ports)
        self.assertEqual(link.snapshot()['state'], pr.UNREACHABLE)


def test_every_scenario_loads_and_says_what_is_invented():
    for name in scenario_names():
        scenario = load_scenario(name)
        assert 'idle' in scenario, name
        assert ('print' in scenario) != ('messages_after_start' in scenario), name
        assert scenario['description'], name
        SimulatedPrinter(scenario)               # its keys are ones the printer takes


def test_every_scenario_says_whether_it_is_invented_or_from_the_log():
    """In its own file, not through its `base`: a fault made up on top of a sequence from
    the log is invented."""
    from simulator.printer import SCENARIOS
    for name in scenario_names():
        with open(os.path.join(SCENARIOS, f'{name}.json'), encoding='utf-8') as fh:
            own = json.load(fh)
        assert own.get('source') in ('invented', 'from the log'), name


# --- The connection check's failures, each on purpose (T5.1) ------------------------------

def _client_tls():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE           # the printer's certificate is its own
    return context


class _MqttClient:
    """Just enough of an MQTT client to see, packet by packet, what the simulated printer
    sends one connection: every read is of a packet the test knows is coming."""

    def __init__(self, sim, access_code=None):
        raw = socket.create_connection(('127.0.0.1', sim.mqtt_port), timeout=None)
        self.conn = _client_tls().wrap_socket(raw)
        body = (sp._encode_string('MQTT') + bytes([4, 0xC2]) + struct.pack('!H', 60)
                + sp._encode_string('test') + sp._encode_string('bblp')
                + sp._encode_string(access_code or sim.access_code))
        self.conn.sendall(sp._packet(1, 0, body))
        kind, _flags, answer = sp._read_packet(self.conn)
        assert kind == 2
        self.return_code = answer[1]

    def subscribe(self, topic):
        self.conn.sendall(sp._packet(8, 2, b'\x00\x01' + sp._encode_string(topic) + b'\x00'))
        kind, _flags, _body = sp._read_packet(self.conn)
        assert kind == 9                          # SUBACK

    def publish(self, topic, document):
        self.conn.sendall(sp._packet(3, 0, sp._encode_string(topic)
                                     + json.dumps(document).encode()))

    def next_packet(self):
        kind, _flags, body = sp._read_packet(self.conn)
        return kind, body

    def ping(self):
        self.conn.sendall(sp._packet(12, 0, b''))

    def close(self):
        self.conn.close()


def _ftps_login(sim, access_code):
    """Log in on the file port as the printer library does; the reply to PASS."""
    raw = socket.create_connection(('127.0.0.1', sim.ftps_port), timeout=None)
    conn = _client_tls().wrap_socket(raw)
    reader = conn.makefile('rb')
    try:
        assert reader.readline().startswith(b'220')
        conn.sendall(b'USER bblp\r\n')
        assert reader.readline().startswith(b'331')
        conn.sendall(f'PASS {access_code}\r\n'.encode())
        return reader.readline().decode().strip()
    finally:
        reader.close()
        conn.close()


def test_the_default_serial_begins_as_an_h2s_does():
    """The fault tables are chosen by the first three characters of the serial (`093`)."""
    assert SimulatedPrinter({'idle': {}, 'print': []}).serial == '0930SIM00000001'


def test_a_connector_subscribed_under_another_serial_hears_nothing():
    with SimulatedPrinter('whole_print') as sim:
        right, wrong = _MqttClient(sim), _MqttClient(sim)
        try:
            right.subscribe(f'device/{sim.serial}/report')
            wrong.subscribe('device/0930SIM99999999/report')
            assert sim.wait_for(lambda: len(sim.subscriptions) == 2)
            # Asked for the whole status under another serial, the printer says nothing.
            wrong.publish('device/0930SIM99999999/request',
                          {'pushing': {'command': 'pushall', 'sequence_id': '0'}})
            sim.publish_message({'print': {'gcode_state': 'IDLE', 'mc_percent': 0}})
            kind, body = right.next_packet()
            assert kind == 3
            topic, offset = sp._string(body, 0)
            assert topic == f'device/{sim.serial}/report'
            assert json.loads(body[offset:]) == {'print': {'gcode_state': 'IDLE',
                                                           'mc_percent': 0}}
            # The printer answers a connection's packets in order and sends a message to
            # every subscriber before `publish_message` returns: the answer to the ping is
            # the first thing the other serial's connection hears, so it heard nothing.
            wrong.ping()
            assert wrong.next_packet() == (13, b'')
            assert sim.pushalls == 0
        finally:
            right.close()
            wrong.close()


@pytest.mark.parametrize('scenario, listening, closed', [
    ('listen_status_only', 'mqtt', 'ftps'),
    ('listen_files_only', 'ftps', 'mqtt'),
])
def test_one_port_only_listens(scenario, listening, closed):
    with SimulatedPrinter(scenario) as sim:
        assert set(sim.ports) == {'mqtt', 'ftps'} and sim.ports[closed]  # a port, refused
        with pytest.raises(ConnectionRefusedError):
            socket.create_connection(('127.0.0.1', sim.ports[closed]), timeout=None).close()
        if listening == 'mqtt':
            client = _MqttClient(sim)
            assert client.return_code == 0
            client.close()
        else:
            assert _ftps_login(sim, sim.access_code).startswith('230')


def test_a_started_printer_leaves_nothing_in_the_temporary_folder(tmp_path, monkeypatch):
    """Its certificate's files are gone once it listens, so a printer that is killed and
    never stopped (`python -m simulator` ended by a signal) leaves nothing behind."""
    monkeypatch.setattr(tempfile, 'tempdir', str(tmp_path))
    with SimulatedPrinter('whole_print') as sim:
        assert list(tmp_path.iterdir()) == []
        assert _ftps_login(sim, sim.access_code).startswith('230')


def test_both_ports_listen_by_default():
    with SimulatedPrinter('whole_print') as sim:
        assert _MqttClient(sim).return_code == 0
        assert _ftps_login(sim, sim.access_code).startswith('230')


@pytest.mark.parametrize('port', ['mqtt', 'ftps'])
def test_a_failed_handshake_is_a_tls_failure_to_the_client(port):
    """The port answers, and the secure connection fails with a reason: neither refused nor
    a silence."""
    with SimulatedPrinter('tls_fail') as sim:
        raw = socket.create_connection(('127.0.0.1', sim.ports[port]), timeout=None)
        try:
            with pytest.raises(ssl.SSLError, match='(?i)handshake'):
                _client_tls().wrap_socket(raw)
        finally:
            raw.close()
        assert sim.logins == []


def test_the_file_port_refuses_a_login_the_status_port_takes():
    with SimulatedPrinter('file_login_refused') as sim:
        client = _MqttClient(sim)
        assert client.return_code == 0
        client.close()
        assert _ftps_login(sim, sim.access_code).startswith('530')
        assert sim.wait_for(lambda: len(sim.logins) == 2)
        assert sorted(sim.logins) == [('ftps', False), ('mqtt', True)]


@pytest.mark.parametrize('key, value', [('listen', 'neither'), ('tls', '1.1'),
                                        ('file_login', 'sometimes')])
def test_a_scenario_with_an_unknown_way_to_fail_is_refused(key, value):
    with pytest.raises(ValueError, match=f"'{key}'.*'{value}'"):
        SimulatedPrinter({'idle': {}, 'print': [], key: value})


# --- Scenarios made of whole messages (T7.1) ----------------------------------------------

WHOLE_MESSAGES = {
    'description': 'A test scenario of whole messages.',
    'source': 'from the log',
    'idle': {'gcode_state': 'IDLE', 'mc_percent': 0, 'subtask_name': ''},
    'other_subtask': 'someone_elses_part',
    'messages_before_start': [
        {'after_s': 0, 'message': {'print': {'command': 'push_status', 'gcode_state': 'FINISH',
                                             'subtask_name': '{other}', 'sn': '{serial}'}}},
        {'after_s': 1.5, 'message': {'info': {'command': 'get_version',
                                              'module': [{'sn': '{serial}'}]}}},
    ],
    'messages_after_start': [
        {'after_s': 0.4, 'message': {'print': {'command': 'push_status', 'gcode_state': 'PREPARE',
                                               'subtask_name': '{subtask}',
                                               'gcode_file': '{file}'}}},
        {'after_s': 2, 'message': {'print': {'command': 'push_status', 'gcode_state': 'RUNNING',
                                             'mc_percent': 1}},
         },
        {'after_s': 7, 'message': {'print': {'command': 'push_status', 'gcode_state': 'FINISH',
                                             'mc_percent': 100}}},
    ],
}


class TestScenarioOfWholeMessages(SimTestCase):
    scenario = WHOLE_MESSAGES

    def test_a_scenario_of_whole_messages_plays_them_in_order_as_written(self):
        serial, stem = self.sim.serial, SUFFIXED[:-len('.gcode.3mf')]
        before = len(self.heard)
        played = []
        while self.sim.step():                   # before a start: the first list, then none
            played.append(self.sim.published[-1])
        self.assertEqual(played, [
            {'print': {'command': 'push_status', 'gcode_state': 'FINISH',
                       'subtask_name': 'someone_elses_part', 'sn': serial}},
            {'info': {'command': 'get_version', 'module': [{'sn': serial}]}},
        ])
        self.wait_to_hear(before + 2, 'the messages before the start')
        path = os.path.join(self.tmp, SUFFIXED)
        with open(path, 'wb') as fh:
            fh.write(CONTENT)
        self.link.upload(path, SUFFIXED)
        self.assertTrue(self.link.start(SUFFIXED))
        # The printer answers a start at once, with the second list's first message.
        self.wait_to_hear(before + 3, 'the answer to the start')
        while self.sim.step():
            played.append(self.sim.published[-1])
        self.wait_to_hear(before + 5, 'the messages after the start')
        heard = [json.loads(payload) for payload, _at in self.heard[before:before + 5]]
        self.assertEqual(heard, [played[0], played[1],
                                 {'print': {'command': 'push_status', 'gcode_state': 'PREPARE',
                                            'subtask_name': stem, 'gcode_file': SUFFIXED}},
                                 *played[2:]])
        self.assertEqual([m['print']['gcode_state'] for m in heard[3:]], ['RUNNING', 'FINISH'])
        self.assertFalse(self.sim.step())
        # A print part is merged into the whole status a request for it is answered with.
        self.assertEqual((self.sim.status['gcode_state'], self.sim.status['mc_percent']),
                         ('FINISH', 100))

    def test_each_message_says_how_long_after_the_one_before_it_came(self):
        self.assertEqual(self.sim.next_after_s(), 0)
        self.sim.step()
        self.assertEqual(self.sim.next_after_s(), 1.5)
        self.sim.step()
        self.assertIsNone(self.sim.next_after_s())   # nothing left before a start


def test_the_first_real_print_at_the_h2s_plays_to_its_end():
    """The first real print at the H2S (Sat 2026-12-05), cut from the log, played whole by
    the simulated printer's own player, never started and with no real wait: a moment of
    PREPARE, RUNNING through the preparing stages and the layers, then FINISH."""
    scenario = load_scenario('first_print_at_the_h2s')
    sim = SimulatedPrinter(scenario)
    while sim.step():
        pass
    sim.start_at_screen('part.gcode.3mf')
    while sim.step():
        pass
    after = sim.published[len(scenario['messages_before_start']):]
    assert len(after) == len(scenario['messages_after_start'])
    states = [m['print']['gcode_state'] for m in after if 'gcode_state' in m.get('print', {})]
    assert [state for i, state in enumerate(states) if state not in states[:i]] == \
        ['PREPARE', 'RUNNING', 'FINISH']
    assert states[-1] == 'FINISH'
    assert (sim.status['gcode_state'], sim.status['mc_percent'], sim.status['subtask_name']) \
        == ('FINISH', 100, 'part')


def test_a_value_with_a_brace_survives():
    sim = SimulatedPrinter({
        'source': 'from the log', 'idle': {},
        'messages_before_start': [{'after_s': 0, 'message': {
            'print': {'note': 'a {{literal}} brace', 'twice': '{{serial}} is {serial}',
                      'json': '{{"a": [1, 2]}}', '{key}': 'keys are as written'}}}],
        'messages_after_start': []})
    assert sim.step()
    assert sim.published[-1] == {'print': {'note': 'a {literal} brace',
                                           'twice': f'{{serial}} is {sim.serial}',
                                           'json': '{"a": [1, 2]}',
                                           '{key}': 'keys are as written'}}


def test_before_a_start_the_names_are_those_of_the_last_file_received():
    sim = SimulatedPrinter({
        'source': 'from the log', 'idle': {},
        'messages_before_start': [
            {'after_s': 0, 'message': {'print': {'subtask_name': '{subtask}', 'f': '{file}'}}},
            {'after_s': 0, 'message': {'print': {'subtask_name': '{subtask}', 'f': '{file}'}}}],
        'messages_after_start': []})
    assert sim.step()
    assert sim.published[-1] == {'print': {'subtask_name': '', 'f': ''}}
    sim.received('part.gcode.3mf')
    assert sim.step()
    assert sim.published[-1] == {'print': {'subtask_name': 'part', 'f': 'part.gcode.3mf'}}


@pytest.mark.parametrize('scenario, says', [
    ({'idle': {}, 'print': [], 'messages_after_start': []}, "'print' or"),
    ({'idle': {}, 'source': 'remembered', 'print': []}, "'source'.*'remembered'"),
    ({'idle': {}, 'messages_after_start': [{'message': {}}]}, "'after_s'"),
    ({'idle': {}, 'messages_after_start': [{'after_s': -1, 'message': {}}]}, "'after_s'"),
    ({'idle': {}, 'messages_after_start': [{'after_s': True, 'message': {}}]}, "'after_s'"),
    ({'idle': {}, 'messages_before_start': [{'after_s': 0, 'message': 'text'}],
      'print': []}, "'message'"),
])
def test_a_scenario_of_messages_in_another_form_is_refused(scenario, says):
    with pytest.raises(ValueError, match=says):
        SimulatedPrinter(scenario)


def test_as_recorded_the_simulator_waits_each_messages_after_s():
    """`python -m simulator --as-recorded`: each message after its `after_s`, measured on
    the run's clock; the rounds move on a fake clock (connector_fakes.ThreadClock)."""
    import io
    from simulator import __main__ as sim_main

    out = io.StringIO()
    clock = ThreadClock()
    stop = clock.event()
    ready = threading.Event()
    holder = {}

    def on_ready(printer):
        holder['printer'] = printer
        ready.set()

    thread = threading.Thread(target=sim_main.run, args=(WHOLE_MESSAGES,),
                              kwargs={'mqtt_port': 0, 'ftps_port': 0, 'step_seconds': 100.0,
                                      'out': out, 'stop': stop, 'ready': on_ready,
                                      'clock': clock, 'as_recorded': True},
                              daemon=True)
    thread.start()
    try:
        assert ready.wait()
        sim = holder['printer']

        def round_after(seconds):
            clock.wait_for_waiters(1)
            clock.advance(seconds)
            clock.wait_for_waiters(1)
            return len(sim.published)

        assert round_after(sim_main.ROUND_SECONDS) == 1         # after_s 0: at once
        assert round_after(1.0) == 1                            # 1.5 s not yet passed
        assert round_after(0.6) == 2                            # now it has
        assert round_after(50.0) == 2                           # nothing until a start
    finally:
        stop.set()
        thread.join()
    assert not thread.is_alive()
    assert '"get_version"' in out.getvalue()


# --- The simulated printer takes a print stop (T11.7) -------------------------------------

#: The two forms of the stop: the printer library's plain one, which the H2S refused on Sat
#: 2026-12-05, and Orca's, which the connector sends, at QoS 1.
STOP_LIBRARY = {'print': {'command': 'stop'}}
STOP_ORCA = {'print': {'command': 'stop', 'param': '', 'sequence_id': '20001'}}


class TestAStopObeyed(SimTestCase):
    scenario = 'stop_obeyed'

    def going(self):
        (ok, _reason), _code = self.run_job()
        self.assertTrue(ok)
        self.step()                                             # RUNNING, partway

    def test_the_librarys_plain_stop_is_refused_with_the_answer_seen_and_the_print_goes_on(self):
        self.going()
        self.assertTrue(self.link._printer.stop_print())        # the library's own message
        self.assertTrue(self.sim.wait_for(lambda: self.sim.stops))
        self.assertEqual(self.sim.stops, [(STOP_LIBRARY['print'], 0, False)])
        self.assertEqual(self.sim.published[-1], {'print': sp.STOP_REFUSED})
        self.assertEqual(self.link.snapshot()['state'], pr.RUNNING)
        self.assertTrue(self.step())                            # the print plays on

    def test_the_connectors_own_stop_is_taken_echoed_and_ends_the_print(self):
        """T11.8: the one stop message as PrinterLink.stop sends it (the connector's code, not
        the library's call), over the real MQTT connection; what a fake cannot show is that
        it leaves the client and arrives as the printer's command, and that the printer's
        echo comes back to the link as an answer to it. Here, not in the joined suite: the
        simulated printer over loopback sockets is the lowest level that shows it."""
        self.going()
        self.assertIs(self.link.stop(), True)
        self.assertTrue(self.sim.wait_for(lambda: self.sim.stops))
        (command, qos, obeyed), = self.sim.stops
        self.assertEqual((command['sequence_id'], qos, obeyed),
                         (self.link.last_stop_sequence, 1, True))
        self.wait_until(lambda: self.link.stop_answers_heard == 1, 'the echo')
        self.assertEqual(self.link.stop_answers(), (self.link.last_stop_sequence, [
            {'result': 'SUCCESS', 'reason': 'SUCCESS', 'err_code': 0,
             'sequence_id': self.link.last_stop_sequence, 'is_from_mqtt': True}]))
        self.wait_until(lambda: self.link.snapshot()['state'] == pr.ERROR, 'the stopped print')

    def test_the_stopped_print_ends_as_a_stop_at_the_screen_was_seen_to(self):
        self.going()
        client = self.link._printer.mqtt_client._client         # paho, as the connector has it
        sent = client.publish(f'device/{self.sim.serial}/request', json.dumps(STOP_ORCA), qos=1)
        sent.wait_for_publish()            # the PUBACK
        self.assertTrue(sent.is_published())
        self.assertTrue(self.sim.wait_for(lambda: self.sim.stops))
        self.assertEqual(self.sim.stops, [(STOP_ORCA['print'], 1, True)])
        self.wait_until(lambda: self.link.raw_report().get('gcode_state') == 'FAILED',
                        'the stopped message')
        self.assertEqual(self.link.raw_report()['print_error'], 0)
        while self.step():
            pass
        self.assertEqual(self.link.raw_report()['print_error'], 0x0300400C)
        self.assertEqual(self.link.raw_report()['stg_cur'], -1)

    def test_a_stop_with_nothing_printing_is_recorded_and_changes_nothing(self):
        self.assertTrue(self.link._printer.stop_print())
        self.assertTrue(self.sim.wait_for(lambda: self.sim.stops))
        self.assertEqual(self.sim.stops, [(STOP_LIBRARY['print'], 0, False)])
        self.assertEqual(self.sim.status['gcode_state'], 'IDLE')


class TestAStopRefused(SimTestCase):
    scenario = 'stop_refused'

    def test_a_stop_in_orcas_form_refused_is_answered_fail_and_the_print_plays_on(self):
        self.run_job()
        self.step()
        self.assertIs(self.link.stop(), True)
        self.wait_until(lambda: self.link.stop_answers_heard == 1, 'the refusal')
        self.assertEqual(self.link.stop_answers()[1], [
            {'result': 'FAIL', 'reason': 'ERROR COMMAND', 'is_from_mqtt': True}])
        self.assertEqual(self.sim.stops[0][2], False)
        while self.step():
            pass
        self.assertEqual(self.link.raw_report()['gcode_state'], 'FINISH')


class TestAStopIgnored(SimTestCase):
    scenario = 'stop_ignored'

    def test_a_stop_ignored_is_recorded_and_the_print_plays_on_to_its_finish(self):
        self.run_job()
        self.step()
        self.assertTrue(self.link._printer.stop_print())
        self.assertTrue(self.sim.wait_for(lambda: self.sim.stops))
        self.assertEqual(self.sim.stops, [(STOP_LIBRARY['print'], 0, False)])
        while self.step():
            pass
        self.assertEqual(self.link.raw_report()['gcode_state'], 'FINISH')


def _report_of(packet):
    kind, body = packet
    assert kind == 3
    _topic, offset = sp._string(body, 0)
    return json.loads(body[offset:])


def test_a_qos_1_command_is_acknowledged_with_its_packet_id_before_it_is_acted_on():
    with SimulatedPrinter('stop_obeyed') as sim:
        client = _MqttClient(sim)
        try:
            client.subscribe(f'device/{sim.serial}/report')
            assert sim.wait_for(lambda: sim.subscriptions)
            sim.start_at_screen('bracket.gcode.3mf')
            assert _report_of(client.next_packet())['print']['gcode_state'] == 'PREPARE'
            client.conn.sendall(sp._packet(3, 0x02, sp._encode_string(
                f'device/{sim.serial}/request') + b'\x12\x34' + json.dumps(STOP_ORCA).encode()))
            assert client.next_packet() == (4, b'\x12\x34')          # PUBACK, its id
            assert _report_of(client.next_packet()) == {'print': sp.stop_taken('20001')}
            assert _report_of(client.next_packet()) == sp.STOPPED_SEEN[0]['message']
        finally:
            client.close()


def test_a_print_started_at_the_screen_plays_the_scenarios_print_under_its_name():
    """No command arrives and no file is sent: someone chose the file on the printer."""
    sim = SimulatedPrinter('whole_print')
    sim.start_at_screen('bracket.gcode.3mf')
    assert (sim.commands, sim.started) == ([], ['bracket.gcode.3mf'])
    first = sim.published[-1]['print']
    assert (first['gcode_state'], first['subtask_name']) == ('PREPARE', 'bracket')
    assert sim.step() and sim.published[-1]['print']['gcode_state'] == 'RUNNING'


def test_the_same_file_started_again_at_the_screen_is_a_new_print_from_its_beginning():
    sim = SimulatedPrinter('whole_print')
    sim.start_at_screen('bracket.gcode.3mf')
    while sim.step():
        pass
    assert sim.status['gcode_state'] == 'FINISH'
    sim.start_at_screen('bracket.gcode.3mf')
    assert sim.started == ['bracket.gcode.3mf'] * 2
    assert sim.status['gcode_state'] == 'PREPARE'


def test_a_waiting_print_is_stopped_too_and_without_stopped_the_ending_seen_plays():
    """A scenario that says nothing of `stopped` ends a stopped print as a stop at the screen
    was seen to end: FAILED with no code, the stage -1, then 0x0300400C, which Orca's table
    for the H2S words "The task was canceled."."""
    scenario = load_scenario('plate_not_in_place')
    assert 'stopped' not in scenario and 'stop' not in scenario
    with SimulatedPrinter(scenario) as sim:
        client = _MqttClient(sim)
        try:
            client.subscribe(f'device/{sim.serial}/report')
            assert sim.wait_for(lambda: sim.subscriptions)
            sim.start_at_screen('bracket.gcode.3mf')
            client.next_packet()
            assert sim.step() and sim.status['gcode_state'] == 'PAUSE'
            client.next_packet()
            client.publish(f'device/{sim.serial}/request', STOP_ORCA)
            assert _report_of(client.next_packet()) == {'print': sp.stop_taken('20001')}
            assert _report_of(client.next_packet()) == sp.STOPPED_SEEN[0]['message']
            assert sim.stops == [(STOP_ORCA['print'], 0, True)]
            while sim.step():
                pass
            assert (sim.status['gcode_state'], sim.status['stg_cur'],
                    sim.status['print_error']) == ('FAILED', -1, 0x0300400C)
        finally:
            client.close()


@pytest.mark.parametrize('scenario, says', [
    ({'idle': {}, 'print': [], 'stop': 'sometimes'}, "'stop'.*'refuse'.*'sometimes'"),
    ({'idle': {}, 'print': [], 'stopped': [{'message': {}}]}, "stopped.*'after_s'"),
    ({'idle': {}, 'print': [], 'stopped': [{'after_s': 0, 'message': 'x'}]}, "'message'"),
])
def test_a_scenario_with_a_stop_in_another_form_is_refused(scenario, says):
    with pytest.raises(ValueError, match=says):
        SimulatedPrinter(scenario)


class WarningAnswerCase(SimTestCase):
    def answered(self, command, error):
        heard = self.link.warning_replies_heard
        self.assertTrue(self.link.answer_warning(command, error, '0'))
        self.wait_until(lambda: self.link.warning_replies_heard == heard + 1, 'the reply')
        sequence, (reply,) = self.link.warning_replies()
        self.assertEqual(reply['sequence_id'], sequence)
        return reply['result']

    def mark(self, mark):
        self.wait_until(lambda: self.link._merged.print.get('err') == mark, f'the pause {mark}')


class TestAFailingPrintAnswered(WarningAnswerCase):
    scenario = 'failing_print_answered'

    def test_resume_goes_on_with_the_print_and_the_warning_does_not_come_back(self):
        self.run_job()
        self.step()
        self.mark('403008003')
        self.assertEqual(self.answered('resume', 0x03008003), 'SUCCESS')
        self.mark('0')
        self.step()
        self.assertEqual(self.sim.status['gcode_state'], 'RUNNING')


class TestAWarningAnswer(WarningAnswerCase):
    """The connector's own message, through the installed printer library and a real MQTT
    connection: what no fake of the client shows is that a message at QoS 0 leaves and that the
    printer's reply comes back."""
    scenario = 'warning_answered'

    def test_resume_brings_the_warning_back_and_ignore_passes_it(self):
        self.run_job()
        self.step()
        self.mark('405008072')
        self.assertFalse(self.sim.step())                      # it stands until answered
        self.assertEqual(self.answered('resume', 0x05008072), 'SUCCESS')
        self.mark('505008072')
        self.assertEqual(self.answered('ignore', 0x0500806E), 'FAIL')   # another warning's
        self.assertEqual(self.answered('ignore', 0x05008072), 'SUCCESS')
        self.mark('0')
        self.assertEqual({qos for _command, qos in self.sim.warnings_answered}, {0})
        self.step()
        self.mark('80500806E')
