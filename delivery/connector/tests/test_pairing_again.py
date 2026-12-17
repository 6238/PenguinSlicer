"""Pairing again (rule 9 of the several printers design), a printer unknown to PenguinSlicer
(rule 11) and the printer of a home of before given its id (`assign`), on the connector's
side. The offer carries the earlier pairing; the answer that gives the token says what
becomes of the printers held:

- `kept` names printers that stay under the new pairing;
- `earlier_removed` clears every printer of the earlier pairing first, and it starts empty;
- neither: the printers of the earlier pairing not named in `kept` are kept as unknown to
  PenguinSlicer, never connected to, and listed on the screen;
- an answer that says nothing of them (a relay of before) keeps every one."""
import json
import os
import shutil

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import last_connection
from penguin_delivery_connector import pairing
from penguin_delivery_connector import run_loop as rl

from test_connector_several_printers import (P1, P2, PAIRED, SERIAL1, SERIAL2, SeveralCase,
                                             printer_entry)

#: A token of the relay's form naming the new pairing (made with a made-up key).
NEW_TOKEN = ('.eJwNyjsOgCAMANC7dJakLcjvHE5uUNC4iCE6Ge8u83svSDvPKnfrEKHozSdLgiGzq2ZGmGDv7bmGWU'
             'pBsHA12W0ekVib2To_ypWOXss4jGwVsSK_YIjEEc0K3w-qZhrW.gIEiHkObRuicbT_JGICI4MXq4RQ')
NEW_PAIRING = {'group': '61a9c0d2e4b7f80012345678', 'paired_at': '2026-12-18T09:12:04Z'}


class PairingAgain(SeveralCase):
    def pair_with(self, answer):
        """`run` with no token offers a code; the relay gives NEW_TOKEN with `answer`."""
        loop = self.make(token='')
        self.relay.exchange_result = NEW_TOKEN
        self.relay.last_paired = answer

        def exchange(code, **offered):
            self.relay.exchanges.append(code)
            self.relay.offers.append(offered)
            self.relay.token = NEW_TOKEN
            return NEW_TOKEN

        self.relay.exchange = exchange
        loop.tick()
        return loop

    def test_the_offer_carries_the_earlier_pairing(self):
        self.pair_with(None)
        assert self.relay.offers == [{'connector': 'd3f8a61c09b27e450', 'pairing': PAIRED}]

    def test_kept_printers_stay_under_the_new_pairing(self):
        loop = self.pair_with({'connector_name': 'Shop', 'kept': [P1, P2],
                               'earlier_removed': False, 'said': True})
        written = cfg.load_config(self.path)
        assert written.token == NEW_TOKEN and written.pairing == NEW_PAIRING
        assert [(p.printer, p.pairing, p.unknown) for p in written.printers] == [
            (P1, NEW_PAIRING['paired_at'], False), (P2, NEW_PAIRING['paired_at'], False)]
        assert [run.id for run in loop.runs] == [P1, P2]
        assert self.said('The printer connector is paired with PenguinSlicer as Shop.')

    def test_the_earlier_pairing_removed_clears_its_printers(self):
        loop = self.pair_with({'connector_name': 'Shop', 'kept': [],
                               'earlier_removed': True, 'said': True})
        assert cfg.load_config(self.path).printers == []
        assert loop.runs == []
        assert self.links[SERIAL1].disconnects == 1 and self.links[SERIAL2].disconnects == 1

    def test_printers_neither_kept_nor_cleared_are_kept_as_unknown_and_never_connected(self):
        loop = self.pair_with({'connector_name': 'Shop', 'kept': [P1],
                               'earlier_removed': False, 'said': True})
        written = cfg.load_config(self.path)
        assert [(p.printer, p.unknown) for p in written.printers] == [(P1, False), (P2, True)]
        assert [run.id for run in loop.runs] == [P1]
        assert self.links[SERIAL2].disconnects == 1
        assert self.said('PenguinSlicer has no record of the printer Garage P1S.')
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        unknown = next(e for e in self.body()['printers'] if e['printer'] == P2)
        assert unknown['state'] == 'unreachable'

    def test_an_answer_that_says_nothing_of_the_printers_keeps_them_all(self):
        loop = self.pair_with(None)
        assert [run.id for run in loop.runs] == [P1, P2]
        assert all(not p.unknown for p in cfg.load_config(self.path).printers)

    def test_the_same_serial_added_again_replaces_an_unknown_printer(self):
        loop = self.pair_with({'connector_name': 'Shop', 'kept': [P1],
                               'earlier_removed': False, 'said': True})
        self.relay.answers.append({'connection_changes': [
            {'id': 'c1e6b04a97d2f3c58', 'printer': 'p4d7a2c90e1f3b685', 'add': True,
             'values': {'serial': SERIAL2, 'address': '192.168.1.42',
                        'access_code': '12345678'}}]})
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        written = cfg.load_config(self.path)
        assert [(p.printer, p.unknown) for p in written.printers] == [
            (P1, False), ('p4d7a2c90e1f3b685', False)]

    def test_a_settings_file_copied_into_a_new_home_and_paired_again_keeps_its_printers(self):
        """Moving the printer connector to another computer: the folder's settings file is
        copied; `pair` there offers its earlier pairing, and the answer keeps the printers."""
        loop = self.make()
        loop.shutdown()
        new_home = os.path.join(self.dir, 'new-computer')
        os.makedirs(new_home)
        shutil.copy(self.path, os.path.join(new_home, 'config.toml'))
        moved = cfg.load_config(os.path.join(new_home, 'config.toml'))
        assert [p.printer for p in moved.printers] == [P1, P2] and moved.pairing == PAIRED
        writer = cfg.SettingsWriter(moved)
        moved.token = ''
        writer.paired(NEW_TOKEN, pairing.token_pairing(NEW_TOKEN), kept=[P1, P2])
        again = cfg.load_config(os.path.join(new_home, 'config.toml'))
        assert [(p.printer, p.unknown) for p in again.printers] == [(P1, False), (P2, False)]
        assert again.connector_id == 'd3f8a61c09b27e450'


class TestAssign(SeveralCase):
    def held(self):
        return [printer_entry('', SERIAL1, '192.168.1.41', pairing='')]

    def test_the_printer_of_before_takes_its_id_and_its_files_follow(self):
        loop = self.make()
        old_note = os.path.join(self.dir, 'start-.json')
        last_connection.save(last_connection.path_in(self.dir), at=5.0, by='run')
        loop.tick()
        assert self.body()['printers'][0]['printer'] is None
        self.relay.answers.append({'assign': {'printer': P1}})
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        written = cfg.load_config(self.path)
        assert [(p.printer, p.pairing) for p in written.printers] == [
            (P1, PAIRED['paired_at'])]
        assert loop.runs[0].id == P1
        assert os.path.exists(last_connection.path_in(self.dir, P1))
        assert loop.runs[0].start_record_path == os.path.join(self.dir, f'start-{P1}.json')
        assert not os.path.exists(old_note)
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        assert self.body()['printers'][0]['printer'] == P1
        assert json.dumps(self.body()).count(SERIAL1) == 0

    def test_a_second_assign_changes_nothing(self):
        loop = self.make()
        self.relay.answers += [{'assign': {'printer': P1}}, {'assign': {'printer': P2}}]
        loop.tick()
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        assert [run.id for run in loop.runs] == [P1]
