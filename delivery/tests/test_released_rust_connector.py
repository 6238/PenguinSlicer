"""Two Rust printer connectors as released, against the relay of now: the one before Prusa printers
(docs/specs/2026-12-29-prusa-printers-design-details.md, "Printer connectors of different ages") and the first
that serves a Prusa, which knows the MK3S+ alone (docs/specs/2026-12-29-prusa-filaments-and-models-models.md).

Each is the released program itself (code 2bfa1dff386e, and code 389ed0ac3db3), built from its commit by `make released-connector`,
run in the harness on the one fake clock beside a stand-in Bambu Lab printer, in a group that also
has a Prusa. The relay's own tests play a connector that lacks `prusa_link`; this one shows that the
program people run prints as before and is never told of what it does not know."""

import contextlib
import json
import os

import pytest

import joined_steps
from harness import ProcessShop, program, wire
from link_faults import CONTENT, SLICED_NAME
from penguin_delivery_relay import kinds
from penguin_delivery_relay import printer_records as prc
from service_fakes import ALEX, CONNECTOR, GROUP, example, sliced_file

BEFORE_PRUSAS, MK3S_ALONE = '3717e64c', '4be4975b'
RELEASED = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '.released')
#: A run of another connector (`PENGUIN_TEST_CONNECTOR`) is of that one alone.
pytestmark = pytest.mark.skipif(wire.named_program() is not None,
                                reason='the run is of the connector PENGUIN_TEST_CONNECTOR names')
LOGIN = ('maker', 'made up words')
VALUES = {'address': '192.168.1.60', 'username': LOGIN[0], 'password': LOGIN[1]}


@contextlib.contextmanager
def running(tmp_path, commit, *models):
    """The connector released at `commit` with its Bambu Lab printer, and a Prusa of each model, which it
    was given while it ran a later program. The first is `shop.prusa`."""
    path = os.path.join(RELEASED, commit, 'connector-test-build')
    assert os.path.exists(path), (
        f'the released printer connector is not built: make -C delivery released-connector '
        f'COMMIT={commit}')
    with ProcessShop(tmp_path, start=program(path)) as shop:
        shop.answers = []
        shop.process.new_answer = lambda path, answer: shop.answers.append(answer) or answer
        shop.online()
        shop.prusas = []
        for number, model in enumerate(models):
            record = dict(example('relay-caller/printer-record-prusa.json'), group=GROUP,
                          connector=CONNECTOR, model=model, name=model)
            record['printer'] = f"{record['printer'][:-1]}{number}"
            shop.prusas.append(record['printer'])
            shop.bench.store.put(prc.printer_name(GROUP, record['printer']),
                                 json.dumps(record).encode())
            shop.relay._fresh_printer(GROUP, record['printer'])
        shop.prusa = shop.prusas[0]
        yield shop


@pytest.fixture
def shop(tmp_path):
    with running(tmp_path, BEFORE_PRUSAS, 'Prusa MK3S+') as shop:
        yield shop


def told_of_it(shop):
    said = json.dumps(shop.answers).lower()
    return [word for word in (shop.prusa, 'prusa', VALUES['password']) if word in said]


def prints(shop):
    """Its Bambu Lab printer prints from a send to its end."""
    sliced = sliced_file(name=SLICED_NAME, data=CONTENT)
    shop.bench.files.add(sliced, CONTENT)
    job = shop.relay.send(ALEX, sliced, printer=shop.printer_id).body['delivery']['id']
    assert shop.drive(900, lambda: shop.final(job))
    assert shop.report(job)['state'] == 'done'
    assert len(shop.printer.started) == 1


def test_its_bambu_lab_printer_prints_from_a_send_to_its_end(shop):
    prints(shop)
    [connector] = shop.relay.printers(ALEX).body['connectors']
    assert connector['connector']['outdated'] is True       # it cannot name a build plate
    assert connector['adds'] == {'prusa': 'not_known', 'prusa_models': 'not_known'}
    assert told_of_it(shop) == []


def test_a_move_needs_nothing_at_the_computer(shop):
    joined_steps.moved_and_prints(shop, sliced_file(name=SLICED_NAME, data=CONTENT), CONTENT)
    assert told_of_it(shop) == []


def test_everything_asked_of_a_prusa_is_refused_and_the_program_hears_nothing_of_it(shop):
    relay = shop.relay
    sliced = sliced_file('0000beef')
    shop.bench.files.add(sliced)
    refused = [relay.add_printer(ALEX, CONNECTOR, 'Second MK3S+', dict(VALUES), 'c' + '1' * 16,
                                 kind=kinds.PRUSA),
               relay.send(ALEX, sliced, printer=shop.prusa),
               relay.connection_change(ALEX, shop.prusa, {'password': VALUES['password']}),
               relay.printer_values(ALEX, shop.prusa)]
    assert [(answer.status, answer.body['code']) for answer in refused] == \
        [(409, 'delivery.connector_lacks_kind')] * 4
    listed = {printer['id']: printer for printer in relay.printers(ALEX).body['printers']}
    assert listed[shop.prusa]['state'] == 'offline'
    assert listed[shop.prusa]['outage']['case'] == 'connector_lacks_kind'
    assert relay.remove_printer(ALEX, shop.prusa).status in (200, 202)
    before = len(shop.answers)
    shop.drive(60)
    assert len(shop.answers) > before
    assert shop.bench.printer_record(printer_id=shop.prusa)['state'] == 'removing'
    assert relay.connector_may_hold((GROUP, CONNECTOR))     # what waits keeps no sync from a hold
    assert told_of_it(shop) == []
    assert shop.listed()['state'] == 'free' and shop.errors == []


def test_the_first_with_prusas_serves_the_mk3s_and_hears_nothing_of_a_later_model(tmp_path):
    with running(tmp_path, MK3S_ALONE, 'Prusa MK3S+', 'Prusa MK4S') as shop:
        first, later = shop.prusas
        prints(shop)
        said = json.dumps(shop.answers)
        assert first in said and later not in said and 'MK4S' not in said
        [connector] = shop.relay.printers(ALEX).body['connectors']
        assert connector['adds'] == {'prusa': 'yes', 'prusa_models': 'not_known'}
        assert connector['connector']['outdated'] is True       # it cannot name a build plate
        refused = shop.relay.add_printer(ALEX, CONNECTOR, 'Second MK4S', dict(VALUES), 'c' + '1' * 16,
                                         kind=kinds.PRUSA, model='Prusa MK4S')
        assert (refused.status, refused.body['code']) == (409, 'delivery.connector_lacks_kind')
        assert shop.errors == []
