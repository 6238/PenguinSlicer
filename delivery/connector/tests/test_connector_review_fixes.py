"""The final review's findings on the connector, each a test that fails for the finding's
reason:

- the connector's relay address defaulted to PenguinCAM's production server, and the connector
  named itself after PenguinCAM: the address is now required, and said so in plain words
  when it is missing; nothing of the connector a person sees or sends names PenguinCAM;
- `pair --fresh` kept no proof that the connector id it offers is its own: it now keeps the
  former token, offers it with the code and drops it once the new token is collected;
- the status command said the server was not reachable when the connector was only not
  paired yet, and printed raw field names when it was;
- the connector's screen said nothing when the printer went away or came back.

Every interval is on the injected fake clock; nothing here waits."""

import io
import os
import re
import shutil
import tempfile
import unittest
from unittest import mock

import penguin_delivery_connector
from penguin_delivery_connector import __main__ as main_mod
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import pairing
from penguin_delivery_connector.relay_client import RelayClient

from connector_fakes import FakeCheck, FakeClock
from test_connector_cli import FakePrinterLink, PairTestCase, PingingRelay
from test_connector_pairing import LoopCase, Response, Session

PACKAGE = os.path.dirname(penguin_delivery_connector.__file__)
DELIVERY = os.path.normpath(os.path.join(PACKAGE, '..', '..'))


# -- the relay's address is required ---------------------------------------------------------

class TestTheAddressIsRequired(PairTestCase):
    def test_pair_without_an_address_says_so_and_writes_nothing(self):
        rc = self.run_pair(['10.0.0.42', '01P00A', '12345678'], argv=[], backend=None)
        self.assertEqual(rc, 2)
        text = self.out.getvalue()
        self.assertIn("there is no address of PenguinSlicer: download connector.py again", text)
        self.assertNotIn('--backend', text)
        self.assertFalse(os.path.exists(self.path))
        self.assertEqual(FakePrinterLink.instances, [])          # asks the printer nothing

    def test_no_setting_holds_an_address_of_its_own(self):
        self.assertEqual(cfg.ConnectorConfig().backend_url, '')
        self.assertFalse(hasattr(cfg, 'DEFAULT_BACKEND_URL'))

    def test_a_settings_file_without_an_address_reads_as_none(self):
        with open(self.path, 'w', encoding='utf-8') as fh:
            fh.write('printer_ip = "10.0.0.42"\n')
        self.assertEqual(cfg.load_config(self.path).backend_url, '')

    def test_run_with_settings_that_hold_no_address_says_so_in_plain_words(self):
        cfg.save_config(cfg.ConnectorConfig(printer_ip='10.0.0.42', printer_serial='01P00A',
                                         access_code='12345678', token='signed'),
                        path=self.path)
        args = main_mod.build_parser().parse_args(['run', '--config', self.path])
        out = io.StringIO()
        clock = FakeClock()
        # Every line of `run` is stamped in its log file, so the wall clock is given too.
        self.assertEqual(main_mod.cmd_run(args, out=out, clock=clock, sleep=clock.sleep,
                                          wall=clock), 2)
        self.assertIn("hold no address for PenguinSlicer", out.getvalue())


# -- one name: PenguinSlicer -----------------------------------------------------------------

class TestOneName(unittest.TestCase):
    def test_the_connector_names_itself_after_penguinslicer(self):
        self.assertTrue(penguin_delivery_connector.USER_AGENT.startswith('penguinslicer-connector/'))

    def test_nothing_the_connector_shows_or_sends_names_penguincam(self):
        found = []
        sources = [os.path.join(PACKAGE, name) for name in sorted(os.listdir(PACKAGE))
                   if name.endswith('.py')]
        sources += [os.path.join(DELIVERY, 'connector', 'pyproject.toml'),
                    os.path.join(DELIVERY, 'Makefile')]
        for path in sources:
            with open(path, encoding='utf-8') as fh:
                for number, line in enumerate(fh, 1):
                    if re.search('penguincam', line, re.IGNORECASE):
                        found.append(f'{os.path.basename(path)}:{number}: {line.strip()}')
        self.assertEqual(found, [])

    def test_the_relay_reads_the_version_under_either_name(self):
        from penguin_delivery_relay.service import version_from_agent
        self.assertEqual(version_from_agent('penguinslicer-connector/1.4.7'), '1.4.7')
        # A connector installed before the name changed is still read.
        self.assertEqual(version_from_agent('penguincam-printer/1.0.0'), '1.0.0')


class TestTheScreenSaysPenguinSlicer(PairTestCase):
    def test_pair_names_penguinslicer_not_the_relay(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        text = self.out.getvalue()
        self.assertIn('PenguinSlicer:  https://example.test', text)
        self.assertNotIn('Relay:', text)
        self.assertNotIn('the relay', text)

    def test_an_already_paired_connector_names_penguinslicers_address(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        cfg.save_token('signed', self.path)
        self.out = io.StringIO()
        self.run_pair([])
        text = self.out.getvalue()
        self.assertIn('already paired', text)
        self.assertIn('PenguinSlicer at https://example.test', text)
        self.assertNotIn('relay', text)


# -- pair --fresh keeps its former token as proof --------------------------------------------

class TestFreshKeepsItsFormerToken(PairTestCase):
    def test_fresh_keeps_the_former_token_apart_from_the_token(self):
        self.run_pair(['10.0.0.42', '01P00A', '12345678'])
        cfg.save_token('signed-a', self.path)
        self.run_pair(['10.0.0.42', '01P00A', '12345678'], argv=['--fresh'])
        written = cfg.load_config(self.path)
        self.assertEqual((written.token, written.former_token), ('', 'signed-a'))

    def test_a_saved_token_drops_the_former_one(self):
        cfg.save_config(cfg.ConnectorConfig(backend_url='https://example.test',
                                         former_token='signed-a'), path=self.path)
        cfg.save_token('signed-b', self.path)
        written = cfg.load_config(self.path)
        self.assertEqual((written.token, written.former_token), ('signed-b', ''))


class TestTheOfferCarriesTheFormerToken(LoopCase):
    def test_the_code_is_offered_with_the_former_token_until_a_new_one_is_collected(self):
        self.config.former_token = 'signed-a'
        cfg.save_config(self.config, path=self.path)
        pairing.save_code(self.code_path, 'B6MQDN77')
        self.relay.exchange_result = None
        loop = self.make()
        loop.tick()
        self.assertEqual(self.relay.offers[-1]['former_token'], 'signed-a')
        self.relay.exchange_result = 'signed-b'
        self.clock.advance(31)
        loop.tick()
        self.assertEqual(loop.config.former_token, '')
        self.assertEqual(cfg.load_config(self.path).former_token, '')

    def test_the_client_sends_the_former_token_as_its_bearer(self):
        session = HeaderSession(Response(404, {'error': 'not paired'}))
        client = RelayClient('https://example.test', session=session)
        self.assertIsNone(client.exchange('B6MQDN77', connector='d3f8a61c09b27e450',
                                          former_token='signed-a'))
        self.assertEqual(session.headers[0]['Authorization'], 'Bearer signed-a')
        self.assertEqual(session.posted[0][1], {'code': 'B6MQDN77',
                                                'connector': 'd3f8a61c09b27e450'})

    def test_without_a_former_token_the_offer_carries_no_bearer(self):
        session = HeaderSession(Response(404, {'error': 'not paired'}))
        client = RelayClient('https://example.test', token='current', session=session)
        client.exchange('B6MQDN77')
        self.assertNotIn('Authorization', session.headers[0])


class HeaderSession(Session):
    """test_connector_pairing's session, keeping each request's headers too."""

    def __init__(self, *responses):
        super().__init__(*responses)
        self.headers = []

    def post(self, url, headers=None, timeout=None, json=None, **kwargs):
        self.headers.append(dict(headers or {}))
        return super().post(url, headers=headers, timeout=timeout, json=json, **kwargs)

    get = post


# -- the printer going away and coming back, on the screen -----------------------------------

class TestThePrinterGoneAndBack(unittest.TestCase):
    def watch(self):
        from penguin_delivery_connector import telemetry as tm
        from penguin_delivery_connector import telling as tl

        self.screen = []
        self.clock = FakeClock()
        telling = tl.Telling(self.screen.append, None, None, lambda: 1796417467.0 + self.clock())
        return tm.PrinterWatch(telling, self.clock, address='10.0.0.42', found_by='typed')

    def said(self):
        return [line[20:] for line in self.screen]

    def test_a_printer_that_goes_away_and_comes_back_is_said_once_each_way(self):
        from penguin_delivery_connector import telling as tl

        watch = self.watch()
        watch('attempting')
        watch('connected')
        self.assertEqual(self.said(), [])                # a first connection says nothing
        lost_at = 1796417467.0 + self.clock()
        watch('lost', reason='timeout')
        for _ in range(7):
            watch('attempting')
            watch('failed', reason='refused', next_try_s=30)
        self.clock.advance(247)
        watch('attempting')
        watch('connected')
        self.assertEqual(self.said(), [
            f'The printer has not answered since {tl.time_of_day(lost_at)}.',
            'The printer is answering again, after 4 minutes.'])

    def test_a_printer_not_answering_at_the_start_is_said_and_so_is_its_answer(self):
        watch = self.watch()
        watch('attempting')
        watch('failed', reason='refused', next_try_s=10)
        watch('attempting')
        watch('failed', reason='refused', next_try_s=10)
        self.clock.advance(10)
        watch('attempting')
        watch('connected')
        self.assertEqual(len(self.said()), 2)
        self.assertTrue(self.said()[0].startswith('The printer has not answered since '))
        self.assertEqual(self.said()[1], 'The printer is answering again, after 10 seconds.')


class TestTheIdleLine(LoopCase):
    def test_the_idle_line_does_not_read_as_a_contradiction(self):
        self.config.token = 'signed'
        cfg.save_config(self.config, path=self.path)
        self.relay.token = 'signed'
        self.printer.set(dict(self.printer.snapshot(), state='running'))
        self.make().tick()
        [line] = self.lines('waiting for a print')
        self.assertEqual(line, 'nothing sent to print: waiting for a print from PenguinSlicer '
                               '(the printer reports running)')


# -- the status command ----------------------------------------------------------------------

class TestStatusInPlainWords(unittest.TestCase):
    def setUp(self):
        FakePrinterLink.instances = []
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.path = os.path.join(self.dir, 'config.toml')
        self.out = io.StringIO()
        self.clock = FakeClock()

    def status(self, token, relay):
        cfg.save_config(cfg.ConnectorConfig(
            backend_url='https://example.test', printer_ip='10.0.0.42',
            printer_serial='01P00A', access_code='12345678', token=token,
            connector_id='d3f8a61c09b27e450'), path=self.path)
        args = main_mod.build_parser().parse_args(['status', '--config', self.path])
        with mock.patch.object(main_mod, 'PrinterLink', FakePrinterLink), \
             mock.patch.object(main_mod, 'RelayClient', lambda *a, **kw: relay), \
             mock.patch.object(main_mod, 'run_check', FakeCheck()):
            main_mod.cmd_status(args, out=self.out, clock=self.clock, sleep=self.clock.sleep,
                                wall=lambda: 1_764_352_000.0)
        return self.out.getvalue()

    def test_a_connector_not_paired_yet_says_so_and_asks_nothing_of_penguinslicer(self):
        pairing.save_code(os.path.join(self.dir, 'pairing-code.json'), '7K3MQ9XW')
        relay = PingingRelay()
        text = self.status('', relay)
        self.assertIn('not paired yet: waiting for the pairing code 7K3M-Q9XW to be typed '
                      'into PenguinSlicer', text)
        self.assertNotIn('not reachable', text)
        self.assertEqual(relay.pings, 0)

    def test_a_connector_with_no_token_and_no_code_says_how_to_pair(self):
        text = self.status('', PingingRelay())
        self.assertIn('PenguinSlicer: not paired: run `uv run connector.py pair`', text)

    def test_a_token_penguinslicer_refuses_is_said_in_plain_words(self):
        from penguin_delivery_connector.relay_client import TokenRejected, Unpaired
        relay = PingingRelay(token='signed')
        relay.ping_error = TokenRejected('the relay rejected the token')
        self.assertIn("it no longer accepts the printer connector's pairing",
                      self.status('signed', relay))
        self.out = io.StringIO()
        relay.ping_error = Unpaired('ping answered 403: this connector has been unpaired')
        self.assertIn('the printer has been unpaired there', self.status('signed', relay))

    def test_a_printer_named_by_its_model_only(self):
        self.assertEqual(main_mod._printer_named(cfg.ConnectorConfig(printer_model='H2S')),
                         'Bambu Lab H2S')

    def test_a_paired_connector_says_in_plain_words_what_penguinslicer_sees(self):
        text = self.status('signed', PingingRelay(token='signed'))
        self.assertIn('PenguinSlicer: answering; it hears the printer connector and shows the '
                      'printer as online', text)
        self.assertNotIn('waiting=', text)
        self.assertNotIn('backend', text)
        self.assertNotIn('connector id', text)
