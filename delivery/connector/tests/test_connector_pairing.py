"""Phase 5's pairing on the connector's side (README-details.md, "Pairing", "Sending and
unpairing", "A connector that was off"): the connector id kept for good, the printer's name and
model offered with the code, a code used once and kept in the pairing code's own file only
until its token is collected, a new code every fifteen minutes, the connector's own words when
it has been unpaired, and a token the relay no longer accepts.

Every interval is on the injected fake clock; nothing here waits."""

import json
import os
import shutil
import stat
import tempfile
import tomllib
import unittest

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import pairing
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.config import ConnectorConfig
from penguin_delivery_connector.relay_client import RelayClient, RelayError, TokenRejected, Unpaired

from connector_fakes import JOB, FakeClock, FakePrinter, FakeRelay


class TempHome(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.path = os.path.join(self.tmp, 'config.toml')
        self.code_path = os.path.join(self.tmp, 'pairing-code.json')


# -- the connector id and the codes ---------------------------------------------------------

class TestIds(unittest.TestCase):
    def test_a_connector_id_is_d_and_sixteen_lowercase_hexadecimal_digits(self):
        seen = set()
        for _ in range(200):
            connector = pairing.new_connector_id()
            self.assertRegex(connector, r'^d[0-9a-f]{16}$')
            seen.add(connector)
        self.assertEqual(len(seen), 200)

    def test_is_connector_id(self):
        self.assertTrue(pairing.is_connector_id('d3f8a61c09b27e450'))
        for bad in ('', 'd3f8a61c09b27e45', 'D3F8A61C09B27E450', 'x3f8a61c09b27e450', None, 7):
            self.assertFalse(pairing.is_connector_id(bad), bad)


# -- the settings file -------------------------------------------------------------------

class TestSettingsFile(TempHome):
    def test_the_connector_id_and_the_printers_name_and_model_are_kept(self):
        cfg.save_config(ConnectorConfig(connector_id='d3f8a61c09b27e450', printer_name='Shop H2S',
                                     printer_model='H2S'), path=self.path)
        loaded = cfg.load_config(self.path)
        self.assertEqual((loaded.connector_id, loaded.printer_name, loaded.printer_model),
                         ('d3f8a61c09b27e450', 'Shop H2S', 'H2S'))

    def test_no_pairing_code_is_ever_written_to_the_settings_file(self):
        cfg.save_config(ConnectorConfig(pairing_code='7K3MQ9XW', token='t'), path=self.path)
        with open(self.path, 'rb') as fh:
            data = tomllib.load(fh)
        self.assertNotIn('pairing_code', data)
        self.assertNotIn('7K3MQ9XW', open(self.path, encoding='utf-8').read())

    def test_the_lasting_code_of_a_connector_as_built_is_read_and_then_dropped(self):
        """An installed connector as built keeps its code in config.toml. It is read, so that
        the connector can still offer it once, and the next write of the file drops it."""
        with open(self.path, 'w', encoding='utf-8') as fh:
            fh.write('backend_url = "https://example.test"\npairing_code = "7K3MQ9XW"\n'
                     'token = ""\n')
        loaded = cfg.load_config(self.path)
        self.assertEqual(loaded.pairing_code, '7K3MQ9XW')
        cfg.save_token('signed', self.path)
        self.assertNotIn('pairing_code', open(self.path, encoding='utf-8').read())

    def test_the_settings_file_is_readable_by_its_owner_only(self):
        cfg.save_config(ConnectorConfig(connector_id='d3f8a61c09b27e450', token='t'), path=self.path)
        self.assertEqual(stat.S_IMODE(os.stat(self.path).st_mode), 0o600)


# -- the pairing code's own file ---------------------------------------------------------

class TestCodeFile(TempHome):
    def test_a_saved_code_is_read_back(self):
        pairing.save_code(self.code_path, '7K3MQ9XW')
        self.assertEqual(pairing.load_code(self.code_path), '7K3MQ9XW')
        self.assertEqual(stat.S_IMODE(os.stat(self.code_path).st_mode), 0o600)

    def test_no_file_is_no_code(self):
        self.assertIsNone(pairing.load_code(self.code_path))

    def test_a_file_that_is_not_a_code_is_no_code(self):
        for text in ('', 'not json', '[]', '{"code": "7K3M-Q9XW"}', '{"code": 12}',
                     '{"format": 1}'):
            with open(self.code_path, 'w', encoding='utf-8') as fh:
                fh.write(text)
            self.assertIsNone(pairing.load_code(self.code_path), text)

    def test_clearing_removes_it_and_a_missing_file_is_already_clear(self):
        pairing.save_code(self.code_path, '7K3MQ9XW')
        self.assertTrue(pairing.clear_code(self.code_path))
        self.assertFalse(os.path.exists(self.code_path))
        self.assertTrue(pairing.clear_code(self.code_path))

    def test_a_save_leaves_no_temporary_file(self):
        pairing.save_code(self.code_path, '7K3MQ9XW')
        self.assertEqual(os.listdir(self.tmp), ['pairing-code.json'])

    def test_a_file_over_its_size_is_no_code(self):
        with open(self.code_path, 'w', encoding='utf-8') as fh:
            fh.write('{"code": "7K3MQ9XW", "pad": "' + 'x' * 5000 + '"}')
        self.assertIsNone(pairing.load_code(self.code_path))

    def test_a_save_that_fails_leaves_the_old_code_and_no_temporary_file(self):
        pairing.save_code(self.code_path, '7K3MQ9XW')
        real = os.replace

        def refused(src, dst):
            raise OSError('disk full')

        os.replace = refused
        try:
            with self.assertRaises(OSError):
                pairing.save_code(self.code_path, 'B6MQDN77')
        finally:
            os.replace = real
        self.assertEqual(pairing.load_code(self.code_path), '7K3MQ9XW')
        self.assertEqual(os.listdir(self.tmp), ['pairing-code.json'])

    def test_a_save_into_a_folder_still_to_be_made_makes_it(self):
        path = os.path.join(self.tmp, 'nested', 'pairing-code.json')
        pairing.save_code(path, '7K3MQ9XW')
        self.assertEqual(pairing.load_code(path), '7K3MQ9XW')

    def test_a_file_that_cannot_be_removed_is_not_clear(self):
        pairing.save_code(self.code_path, '7K3MQ9XW')
        real = os.unlink

        def refused(path):
            raise PermissionError('no')

        os.unlink = refused
        try:
            self.assertFalse(pairing.clear_code(self.code_path))
        finally:
            os.unlink = real


# -- the relay client --------------------------------------------------------------------

class Response:
    def __init__(self, status, body, content_type='application/json'):
        self.status_code = status
        self._body = body
        self.headers = {'Content-Type': content_type}
        self.text = json.dumps(body)

    def json(self):
        return self._body


class Session:
    def __init__(self, *responses):
        self.responses = list(responses)
        self.posted = []

    def post(self, url, headers=None, timeout=None, json=None, **kwargs):
        self.posted.append((url, json))
        return self.responses.pop(0)

    get = post


class TestClient(unittest.TestCase):
    def test_the_offer_carries_the_connector_id_and_the_earlier_pairing(self):
        session = Session(Response(200, {'token': 'signed'}))
        client = RelayClient('https://relay.test', session=session)
        earlier = {'group': '61a9c0d2e4b7f80012345678', 'paired_at': '2026-11-21T16:04:52Z'}
        self.assertEqual(client.exchange('7K3MQ9XW', connector='d3f8a61c09b27e450',
                                         pairing=earlier), 'signed')
        self.assertEqual(session.posted, [('https://relay.test/printer/connector/pair',
                                           {'code': '7K3MQ9XW', 'connector': 'd3f8a61c09b27e450',
                                            'pairing': earlier})])

    def test_an_offer_with_no_earlier_pairing_says_null(self):
        session = Session(Response(404, {'error': 'not paired'}))
        client = RelayClient('https://relay.test', session=session)
        self.assertIsNone(client.exchange('7K3MQ9XW', connector='d3f8a61c09b27e450'))
        self.assertEqual(session.posted[0][1], {'code': '7K3MQ9XW',
                                                'connector': 'd3f8a61c09b27e450',
                                                'pairing': None})

    def test_a_403_unpaired_on_every_route_with_a_token_is_unpaired(self):
        calls = {'sync': lambda c: c.sync({'state': 'idle'}),
                 'ack': lambda c: c.ack('j1234abcd', True),
                 'start': lambda c: c.start_gate('j1234abcd', 'i'),
                 'ping': lambda c: c.ping()}
        for name, call in calls.items():
            client = RelayClient('https://relay.test', token='t',
                                 session=Session(Response(403, {'error': 'unpaired'})))
            with self.assertRaises(Unpaired, msg=name):
                call(client)

    def test_another_403_is_a_plain_failure_not_an_unpairing(self):
        client = RelayClient('https://relay.test', token='t',
                             session=Session(Response(403, {'error': 'HTTPS required'})))
        with self.assertRaises(RelayError) as caught:
            client.sync({'state': 'idle'})
        self.assertNotIsInstance(caught.exception, Unpaired)

    def test_an_unpairing_is_no_token_rejection(self):
        """Told apart: a rejected token pairs again with a new code at once; an unpaired
        connector waits for a person."""
        self.assertFalse(issubclass(Unpaired, TokenRejected))


# -- the run loop ------------------------------------------------------------------------

class LoopCase(TempHome):
    def setUp(self):
        super().setUp()
        self.clock = FakeClock()
        self.logged = []
        self.saved_tokens = []
        self.config = ConnectorConfig(backend_url='https://example.test', printer_ip='10.0.0.42',
                                   printer_serial='01P00A', access_code='12345678',
                                   connector_id='d3f8a61c09b27e450', printer_name='Shop H2S',
                                   printer_model='H2S', token='', path=self.path)
        cfg.save_config(self.config, path=self.path)
        self.relay = FakeRelay()
        self.printer = FakePrinter()
        self.codes = iter(['NEWC0DE1', 'NEWC0DE2', 'NEWC0DE3'])

    def make(self, **overrides):
        kwargs = dict(clock=self.clock, sleep=self.clock.sleep,
                      log=lambda *a: self.logged.append(' '.join(str(x) for x in a)),
                      executor=rl.InlineExecutor(), download_dir=self.tmp,
                      rand=lambda: 0.0, instance='connector-test',
                      save_token=self.save_token, pairing_code_path=self.code_path,
                      new_code=lambda: next(self.codes))
        kwargs.update(overrides)
        return rl.RunLoop(self.config, self.relay, self.printer, **kwargs)

    def save_token(self, token, path):
        self.saved_tokens.append(token)
        cfg.save_token(token, path)

    def lines(self, needle):
        return [line for line in self.logged if needle in line]

    def text(self):
        return '\n'.join(self.logged)


class TestOffering(LoopCase):
    def test_the_code_in_its_file_is_offered_with_the_connector_id_and_no_earlier_pairing(self):
        pairing.save_code(self.code_path, 'B6MQDN77')
        self.relay.exchange_result = None
        self.make().tick()
        self.assertEqual(self.relay.exchanges, ['B6MQDN77'])
        self.assertEqual(self.relay.offers[-1], {'connector': 'd3f8a61c09b27e450',
                                                 'pairing': None})
        self.assertIn('B6MQ-DN77', self.text())

    def test_once_the_token_is_collected_the_code_is_kept_nowhere(self):
        pairing.save_code(self.code_path, 'B6MQDN77')
        loop = self.make()
        loop.tick()
        self.assertEqual(self.saved_tokens, ['signed'])
        self.assertFalse(os.path.exists(self.code_path))
        self.assertEqual(loop.config.pairing_code, '')
        on_disk = open(self.path, encoding='utf-8').read()
        self.assertNotIn('B6MQDN77', on_disk)
        self.assertEqual(cfg.load_config(self.path).token, 'signed')
        self.assertEqual(self.lines('paired with PenguinSlicer'),
                         ['The printer connector is paired with PenguinSlicer.'])

    def test_a_code_still_unpaired_after_fifteen_minutes_is_replaced_and_shown(self):
        pairing.save_code(self.code_path, 'B6MQDN77')
        self.relay.exchange_result = None
        loop = self.make()
        loop.tick()                                  # first offer at 0
        self.clock.advance(pairing.PAIRING_CODE_SECONDS - 1)
        loop.tick()
        self.assertEqual(set(self.relay.exchanges), {'B6MQDN77'})
        self.clock.advance(1)
        loop.tick()
        self.assertEqual(self.relay.exchanges[-1], 'NEWC0DE1')
        self.assertEqual(pairing.load_code(self.code_path), 'NEWC0DE1')
        self.assertIn('NEWC-0DE1', self.text())
        self.assertEqual(len(self.lines('ran out')), 1)
        # ... and that one gets its own fifteen minutes.
        self.clock.advance(pairing.PAIRING_CODE_SECONDS)
        loop.tick()
        self.assertEqual(self.relay.exchanges[-1], 'NEWC0DE2')

    def test_a_connector_with_no_code_and_no_token_makes_one_and_offers_it(self):
        """The several printers design: `run` with no token makes a pairing code, writes it
        to its file and offers it every six seconds; it syncs nothing."""
        self.relay.exchange_result = None
        loop = self.make()
        loop.tick()
        self.assertEqual(self.relay.exchanges, ['NEWC0DE1'])
        self.assertEqual(pairing.load_code(self.code_path), 'NEWC0DE1')
        self.assertIn('NEWC-0DE1', self.text())
        self.clock.advance(rl.EXCHANGE_INTERVAL)
        loop.tick()
        self.assertEqual(self.relay.exchanges, ['NEWC0DE1', 'NEWC0DE1'])
        self.assertEqual(self.relay.syncs, [])

    def test_a_code_written_by_pair_while_it_runs_is_taken_up(self):
        pairing.save_code(self.code_path, 'AAAA2222')
        self.relay.exchange_result = None
        loop = self.make()
        loop.tick()
        self.assertEqual(self.relay.exchanges, ['AAAA2222'])
        pairing.save_code(self.code_path, 'B6MQDN77')
        self.clock.advance(1)
        loop.tick()
        self.assertEqual(self.relay.exchanges, ['AAAA2222', 'B6MQDN77'])

    def test_a_new_code_written_by_pair_replaces_the_one_being_offered_at_once(self):
        """`pair` run again while `run` offers code A writes code B: the next offer is B,
        with fifteen minutes of its own, and B pairs."""
        pairing.save_code(self.code_path, 'AAAA2222')
        self.relay.exchange_result = None
        loop = self.make()
        loop.tick()
        self.assertEqual(self.relay.exchanges, ['AAAA2222'])
        self.clock.advance(10 * 60)                   # A has been offered ten minutes
        loop.tick()
        pairing.save_code(self.code_path, 'BBBB3333')
        self.clock.advance(30)
        self.relay.exchange_result = 'signed'
        loop.tick()
        self.assertEqual(self.relay.exchanges[-1], 'BBBB3333')
        self.assertIn('BBBB-3333', self.text())
        self.assertEqual(cfg.load_config(self.path).token, 'signed')
        self.assertFalse(os.path.exists(self.code_path))

    def test_a_new_code_from_pair_gets_its_own_fifteen_minutes(self):
        pairing.save_code(self.code_path, 'AAAA2222')
        self.relay.exchange_result = None
        loop = self.make()
        loop.tick()
        self.clock.advance(14 * 60)
        loop.tick()
        pairing.save_code(self.code_path, 'BBBB3333')
        self.clock.advance(30)
        loop.tick()
        self.clock.advance(5 * 60)                    # A's fifteen minutes are long over
        loop.tick()
        self.assertEqual(self.relay.exchanges[-1], 'BBBB3333')
        self.assertEqual(self.lines('ran out'), [])

    def test_a_used_code_left_in_its_file_is_never_offered_again(self):
        """The code's file could not be removed once its token was collected; after the
        token is refused the connector offers a new code, never the used one."""
        pairing.save_code(self.code_path, 'B6MQDN77')
        real_clear = pairing.clear_code
        pairing.clear_code = lambda path: False
        self.addCleanup(setattr, pairing, 'clear_code', real_clear)
        loop = self.make()
        loop.tick()
        self.assertEqual(cfg.load_config(self.path).token, 'signed')
        pairing.clear_code = real_clear
        self.relay.sync_error = TokenRejected('repair')
        self.relay.exchange_result = None
        self.clock.advance(5)
        loop.tick()
        for _ in range(10):
            self.clock.advance(30)
            loop.tick()
        self.assertEqual(set(self.relay.exchanges), {'B6MQDN77', 'NEWC0DE1'})
        self.assertEqual(self.relay.exchanges.count('B6MQDN77'), 1)

    def test_printer_text_trims_and_cuts_a_longer_name_to_64_characters(self):
        self.assertEqual(pairing.MAX_PRINTER_TEXT, 64)
        self.assertEqual(pairing.printer_text('  ' + 'N' * 64 + '  '), 'N' * 64)
        self.assertEqual(pairing.printer_text('N' * 65), 'N' * 64)
        self.assertEqual(pairing.printer_text('abc' + 'N' * 200), ('abc' + 'N' * 200)[:64])
        self.assertIsNone(pairing.printer_text('   '))

    def test_a_connector_as_built_with_no_connector_id_offers_its_code_without_one(self):
        self.config.connector_id = ''
        self.config.pairing_code = '7K3MQ9XW'
        self.relay.exchange_result = None
        self.make(pairing_code_path=None).tick()
        self.assertEqual(self.relay.exchanges, ['7K3MQ9XW'])
        self.assertNotIn('connector', self.relay.offers[-1])


if __name__ == '__main__':
    unittest.main()
