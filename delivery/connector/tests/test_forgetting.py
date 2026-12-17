"""The connector forgets a printer only on an explicit word naming it, and clears itself only
on an explicit word that its pairing was removed (rules 6 and 8 of the several printers
design, "Adding and removing across a restart"). When in doubt, it keeps:

- `forget` naming a printer id: the printer leaves the settings file and its run stops; no
  start is sent to it, a yes from the gate in hand or not;
- `403 removed` naming its own pairing, answering a request made with the token held now:
  every collected addition is abandoned, every printer of that pairing and the token are
  forgotten, and a new pairing code is shown; printers of earlier pairings kept as unknown
  stay;
- a bare `403`: token and printers kept, said once, tried again by the one retry policy;
- `401 repair`: the token goes, every printer stays, a new pairing code is shown;
- a `403` that is not the relay's JSON, one naming another pairing, one to a token no longer
  held: nothing is forgotten."""
import json
import os

from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import pairing
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector.relay_client import (ChallengeDetected, Removed, TokenRejected,
                                                     Unpaired)

from connector_fakes import running
from test_connector_several_printers import (P1, P2, P3, PAIRED, SERIAL1, SERIAL2, SeveralCase,
                                             job, printer_entry)

ADDITION = {'id': 'c1e6b04a97d2f3c58', 'printer': P3, 'add': True,
            'values': {'serial': '01S00C000000003', 'address': '192.168.1.43',
                       'access_code': '12345678'}}


class TestForget(SeveralCase):
    def test_forget_removes_the_printer_from_the_settings_and_stops_its_run(self):
        loop = self.make()
        self.relay.answers.append({'forget': [P2]})
        loop.tick()
        assert [run.id for run in loop.runs] == [P1]
        assert [p.printer for p in cfg.load_config(self.path).printers] == [P1]
        assert self.links[SERIAL2].disconnects == 1
        assert P2 in loop.writer.forgotten
        assert self.said('Garage P1S was removed in PenguinSlicer. This printer connector no '
                         'longer keeps its access code.')
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        assert [e['printer'] for e in self.body()['printers']] == [P1]

    def test_an_answer_that_leaves_a_printer_out_changes_nothing(self):
        loop = self.make()
        self.relay.answers.append({'printers': [{'printer': P1, 'name': 'Shop H2S',
                                                 'printer_family': None}]})
        loop.tick()
        assert [run.id for run in loop.runs] == [P1, P2]
        assert len(cfg.load_config(self.path).printers) == 2

    def test_forget_comes_before_an_addition_of_the_same_answer(self):
        """A printer removed and added again (a new id, the same serial) ends held once,
        under the new id."""
        loop = self.make()
        again = dict(ADDITION, values=dict(ADDITION['values'], serial=SERIAL2))
        self.relay.answers.append({'forget': [P2], 'connection_changes': [again]})
        loop.tick()
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        held = cfg.load_config(self.path).printers
        assert [(p.printer, p.printer_serial) for p in held] == [(P1, SERIAL1), (P3, SERIAL2)]

    def test_forget_during_a_check_writes_nothing(self):
        class Held:
            def __init__(self):
                self.pending = []

            def submit(self, fn):
                self.pending.append(fn)

        held = Held()
        loop = self.make(addition_executor=held)
        self.relay.answers += [{'connection_changes': [ADDITION]}, {'forget': [P3]}]
        loop.tick()                                   # collected, its check started
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()                                   # `forget` arrives during the check
        held.pending.pop(0)()                         # the check ends
        assert cfg.load_config(self.path).printer_entry(P3) is None
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        assert self.body()['checking'] == [] and self.body()['connection_changes'] == []

    def test_no_start_is_sent_after_forget_even_with_the_gates_yes_in_hand(self):
        loop = self.make()
        run = loop.runs[1]

        def gate(job_id, instance):
            run.loop._forget(P2)                       # forget arrives between gate and start
            return 'start'

        self.relay.start_gate = gate
        self.relay.answers.append({'jobs': [job('j00000002', P2)]})
        loop.tick()
        assert self.links[SERIAL2].starts == []
        assert self.relay.acks == []
        assert self.said('PenguinSlicer removed this printer; the job goes no further')

    def test_a_forgotten_printers_note_and_file_of_the_last_connection_go(self):
        loop = self.make()
        note = os.path.join(self.dir, f'start-{P2}.json')
        last = os.path.join(self.dir, f'last-connection-{P2}.json')
        for path in (note, last):
            with open(path, 'w', encoding='utf-8') as handle:
                handle.write('{}')
        self.relay.answers.append({'forget': [P2]})
        loop.tick()
        assert not os.path.exists(note) and not os.path.exists(last)


class TestRefusals(SeveralCase):
    def held(self):
        return [printer_entry(P1, SERIAL1, '192.168.1.41', name='Shop H2S'),
                printer_entry(P2, SERIAL2, '192.168.1.42', name='Old one', unknown=True,
                              pairing='2026-10-01T00:00:00Z')]

    def removed(self, pairing=PAIRED['paired_at'], token='signed'):
        return Removed('sync answered 403', pairing, token)

    def test_403_removed_of_its_own_pairing_forgets_that_pairings_printers_and_the_token(self):
        loop = self.make()
        loop.pending_acks['j1234abcd'] = dict(ok=True, reason=None, code=None, detail=None,
                                              due=self.clock() + 60, wait=5.0)
        self.relay.sync_error = self.removed()
        self.relay.exchange_result = None
        loop.tick()
        written = cfg.load_config(self.path)
        assert written.token == '' and [p.printer for p in written.printers] == [P2]
        assert loop.runs == [] and self.links[SERIAL1].disconnects == 1
        assert loop.pending_acks == {}
        assert self.said('Someone removed this printer connector in PenguinSlicer.')
        assert self.said('Pairing code: NEWC-0DE1.')
        assert pairing.load_code(os.path.join(self.dir, 'pairing-code.json')) == 'NEWC0DE1'
        self.clock.advance(rl.EXCHANGE_INTERVAL)
        loop.tick()
        assert self.relay.exchanges == ['NEWC0DE1']
        assert self.relay.offers[-1]['pairing'] == PAIRED   # its earlier pairing, removed

    def test_403_removed_abandons_every_collected_addition(self):
        class Held:
            def __init__(self):
                self.pending = []

            def submit(self, fn):
                self.pending.append(fn)

        held = Held()
        loop = self.make(addition_executor=held)
        self.relay.answers.append({'connection_changes': [ADDITION]})
        loop.tick()
        self.relay.sync_error = self.removed()
        self.clock.advance(rl.SYNC_INTERVAL)
        loop.tick()
        held.pending.pop(0)()
        assert cfg.load_config(self.path).printer_entry(P3) is None
        assert loop.additions.checking() == []

    def test_403_removed_said_twice_acts_once(self):
        loop = self.make()
        loop._on_removed(self.removed())
        loop._on_removed(self.removed())
        assert len(self.said('Someone removed this printer connector')) == 1

    def test_403_removed_at_the_gate_starts_nothing_and_removes_the_file(self):
        loop = self.make()
        self.relay.gate_outcomes = [self.removed()]
        self.relay.answers.append({'jobs': [job('j00000001', P1)]})
        loop.tick()
        link = self.links[SERIAL1]
        assert link.starts == [] and link.deleted == [link.uploads[0][0]]
        assert cfg.load_config(self.path).token == ''

    def test_403_removed_naming_another_pairing_forgets_nothing(self):
        loop = self.make()
        self.relay.sync_error = self.removed(pairing='2025-01-01T00:00:00Z')
        loop.tick()
        assert cfg.load_config(self.path).token == 'signed'
        assert [run.id for run in loop.runs] == [P1]
        assert self.said("PenguinSlicer did not recognise this printer connector's pairing")

    def test_403_removed_to_a_token_no_longer_held_is_ignored(self):
        loop = self.make()
        loop._on_removed(self.removed(token='an-earlier-token'))
        assert cfg.load_config(self.path).token == 'signed'
        assert [run.id for run in loop.runs] == [P1]
        assert self.logged == [] or not self.said('Someone removed')

    def test_a_bare_403_keeps_token_and_printers_says_it_once_and_tries_again(self):
        loop = self.make()
        for _ in range(3):
            self.relay.sync_error = Unpaired('sync answered 403', 'signed')
            loop.tick()
            self.clock.advance(120)
        assert cfg.load_config(self.path).token == 'signed'
        assert len(cfg.load_config(self.path).printers) == 2
        assert len(self.said("did not recognise this printer connector's pairing")) == 1
        assert len(self.relay.bodies) == 3            # tried again after each wait
        loop.tick()
        assert len(self.relay.bodies) == 4

    def test_a_bare_403_at_the_gate_is_asked_again(self):
        loop = self.make()
        self.relay.gate_outcomes = [Unpaired('start answered 403', 'signed'), 'start']
        self.relay.answers.append({'jobs': [job('j00000001', P1)]})
        loop.tick()
        assert len(self.links[SERIAL1].starts) == 1 and len(self.relay.gates) >= 2

    def test_401_forgets_the_token_keeps_every_printer_and_shows_a_new_code(self):
        loop = self.make()
        self.relay.sync_error = TokenRejected('repair')
        loop.tick()
        written = cfg.load_config(self.path)
        assert written.token == '' and len(written.printers) == 2
        assert [run.id for run in loop.runs] == [P1]
        assert self.said('Pairing code: NEWC-0DE1.')
        assert self.said("PenguinSlicer no longer accepts this printer connector's pairing")

    def test_a_403_that_is_not_the_relays_json_forgets_nothing(self):
        loop = self.make()
        self.relay.sync_error = ChallengeDetected('expected JSON from PenguinSlicer')
        loop.tick()
        assert cfg.load_config(self.path).token == 'signed'
        assert [run.id for run in loop.runs] == [P1]

    def test_nothing_on_the_screen_names_a_value(self):
        loop = self.make()
        self.relay.sync_error = self.removed()
        loop.tick()
        text = '\n'.join(self.logged)
        for value in (SERIAL1, '192.168.1.41', 'code0001'):
            assert value not in text
        assert 'signed' not in json.dumps(self.relay.offers)
