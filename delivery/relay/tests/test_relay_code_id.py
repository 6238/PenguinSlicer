"""The connector's code id and build time: the relay reads them from each request's
`User-Agent` (`penguinslicer-connector/<code id> (built <build time>)`), writes them on the
connector's lines and shows them in the printer object. They decide nothing: no connector is
refused for them, and whether a connector is out of date is its abilities' to say
(test_relay_abilities.py). A connector of before code ids, which sent a version number there,
is read as neither known (contracts/connector-relay.md, "Old and new together")."""

import pytest

from penguin_delivery_relay.abilities import HEADER, RELAYS
from penguin_delivery_relay.service import code_from_agent

from service_fakes import ALEX, BUILD_TIME, CODE_OF, IDLE, Bench

NEW = f'penguinslicer-connector/{CODE_OF} (built {BUILD_TIME})'
#: What a connector of before code ids sends.
OLD = 'penguinslicer-connector/1.1.0'
NOT_KNOWN = {'code_of': None, 'build_time': None}


def ask(bench, route, agent, listed=RELAYS):
    headers = {'Authorization': f'Bearer {bench.token}', HEADER: ','.join(sorted(listed))}
    if agent is not None:
        headers['User-Agent'] = agent
    return {
        'sync': lambda: bench.client.post('/printer/connector/sync', json=IDLE, headers=headers),
        'ping': lambda: bench.client.get('/printer/connector/ping', headers=headers),
    }[route]()


def code(line):
    """A `connector_request` line leaves out what is not known, as every relay line does."""
    return {'code_of': line.get('code_of'), 'build_time': line.get('build_time')}


def test_every_connector_line_carries_the_code_id_and_build_time_its_agent_names():
    bench = Bench().paired()
    ask(bench, 'sync', NEW)
    assert code(bench.log.events('connector_request')[-1]) == {
        'code_of': CODE_OF, 'build_time': BUILD_TIME}
    ask(bench, 'ping', f'penguinslicer-connector/{CODE_OF}')
    assert code(bench.log.events('connector_request')[-1]) == {
        'code_of': CODE_OF, 'build_time': None}
    for agent in (OLD, None):
        ask(bench, 'ping', agent)
        line = bench.log.events('connector_request')[-1]
        assert code(line) == NOT_KNOWN
        assert 'connector_version' not in line


@pytest.mark.parametrize('agent', [
    OLD, 'penguincam-printer/1.0.0', 'penguinslicer-connector/unpacked', '',
    f'penguinslicer-connector/{CODE_OF.upper()}', f'penguinslicer-connector/{CODE_OF}0',
    f'penguinslicer-connector/{CODE_OF[:-1]}', f'penguinslicer-connector/{CODE_OF} ',
    f' penguinslicer-connector/{CODE_OF}', f'penguinslicer-connector/{CODE_OF[:-1]}٣',
    f'{NEW} extra', f'penguinslicer-connector/{CODE_OF} (built {BUILD_TIME}',
    f'penguinslicer-connector/{CODE_OF}\n(built {BUILD_TIME})', 'p' * 100_000,
    f'penguinslicer-connector/{CODE_OF} (built ２０２６-12-05T22:03:11Z)'])
def test_a_user_agent_not_of_the_exact_form_names_no_code(agent):
    assert code_from_agent(agent) == NOT_KNOWN


@pytest.mark.parametrize('built', ['2026-13-05T22:03:11Z', '2026-02-30T22:03:11Z',
                                   '2026-12-05T25:03:11Z', '2026-12-05T22:61:11Z',
                                   '0000-12-05T22:03:11Z'])
def test_a_build_time_that_names_no_real_moment_is_not_known_and_the_code_id_is_kept(built):
    assert code_from_agent(f'penguinslicer-connector/{CODE_OF} (built {built})') == {
        'code_of': CODE_OF, 'build_time': None}


@pytest.mark.parametrize('value', [None, 3, b'penguinslicer-connector/fd9f31483dc2'])
def test_an_agent_that_is_not_text_names_no_code(value):
    assert code_from_agent(value) == NOT_KNOWN


def test_the_printer_object_names_the_code_and_its_abilities_say_whether_it_is_outdated():
    bench = Bench().paired()
    ask(bench, 'sync', NEW)
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'code_of': CODE_OF, 'build_time': BUILD_TIME, 'outdated': False}
    ask(bench, 'sync', OLD, listed=())
    assert bench.relay.printer(ALEX).body['printer']['connector'] == {
        'code_of': None, 'build_time': None, 'outdated': True}
