"""The simulated PrusaLink answers as PrusaLink's source says (simulator/prusalink.py): the sign-in, what
is sent, started and stopped, and the times, which this test moves. The printer connector against it is
connector-rust/tests/test_prusalink.py."""

import http.client
import json
import re

import pytest

from simulator import prusalink
from simulator.prusalink import ANSWERS, FILES, JOB, REPLIES, SimulatedPrusaLink, md5

NAME = 'part-j01234567.gcode'
SEND = {'Content-Type': 'text/x.gcode', 'Overwrite': '?1'}


class Asker:
    """A client by the standard's own example of `MD5-sess`, written apart from the connector's."""

    def __init__(self, link):
        self.link, self.challenge, self.answered = link, {}, 0

    def ask(self, method, path, body=None, agent='a', password=None, **headers):
        """(the status, the body, the challenge given)."""
        if self.challenge:
            headers['Authorization'] = self._signature(method, path, password or self.link.password)
        connection = http.client.HTTPConnection('127.0.0.1', self.link.port)
        connection.request(method, path, body, {'User-Agent': agent, **headers})
        answer = connection.getresponse()
        data = answer.read()
        connection.close()
        given = answer.headers.get('WWW-Authenticate', '')
        if given:
            self.challenge = dict(re.findall(r'(\w+)="([^"]*)"', given))
        is_json = answer.headers['Content-Type'] == 'application/json'
        return answer.status, json.loads(data) if is_json and data else None, given

    def _signature(self, method, path, password):
        nonce, self.answered = self.challenge['nonce'], self.answered + 1
        who = md5(md5(f'{self.link.username}:{self.challenge["realm"]}:{password}') + f':{nonce}:c')
        proof = md5(f'{who}:{nonce}:{self.answered:08x}:c:auth:{md5(f"{method}:{path}")}')
        return (f'Digest username="{self.link.username}", realm="{self.challenge["realm"]}", '
                f'nonce="{nonce}", uri="{path}", algorithm="MD5-sess", qop="auth", '
                f'nc={self.answered:08x}, cnonce="c", response="{proof}"')

    def status(self):
        return self.ask('GET', '/api/v1/status')[1]


class Clock:
    now = 100.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def link(clock):
    with SimulatedPrusaLink(clock=clock) as link:
        yield link


@pytest.fixture
def asker(link):
    asker = Asker(link)
    assert asker.ask('GET', '/api/version')[0] == 401
    return asker


def sent(asker, clock, name=NAME, data=b'G28\n'):
    assert asker.ask('PUT', FILES + name, data, **SEND)[0] == 201
    clock.now += prusalink.FOUND_AFTER_S


def test_a_request_is_signed_by_a_challenge_that_runs_out(link, asker, clock):
    assert asker.ask('GET', '/api/version')[:2] == (200, ANSWERS['version'])
    assert asker.ask('GET', '/api/v1/info')[:2] == (200, ANSWERS['info'])
    clock.now += prusalink.CHALLENGE_S
    status, _, given = asker.ask('GET', '/api/version')
    assert (status, 'stale=true' in given) == (401, True)
    assert asker.ask('GET', '/api/version', agent='another')[0] == 401
    status, _, given = asker.ask('GET', '/api/version', agent='another', password='wrong')
    assert (status, 'stale' in given) == (401, False)


def test_a_file_is_found_a_second_after_it_came(link, asker, clock):
    assert asker.ask('PUT', FILES + NAME, b'G28\n', **SEND)[0] == 201
    assert asker.ask('POST', FILES + NAME)[:2] == (404, REPLIES['start_not_found']['body'])
    clock.now += prusalink.FOUND_AFTER_S
    assert asker.ask('POST', FILES + NAME)[0] == 204
    assert (link.files, link.started) == ({NAME: b'G28\n'}, [NAME])


def test_what_it_does_not_take(link, asker, clock):
    sent(asker, clock)
    for path, body, headers, status in (
            ('a%3Fb.gcode', b'x', SEND, 400),
            (NAME, b'x', {'Overwrite': '?1'}, 415),
            (NAME, b'x', {'Content-Type': 'text/x.gcode'}, 409),
            # A block of one byte at the end is its own fault.
            (NAME, b'x' * (prusalink.BLOCK + 1), SEND, 400)):
        assert asker.ask('PUT', FILES + path, body, **headers)[0] == status, (path, headers)
    assert link.files == {NAME: b'G28\n'}


def test_a_print_goes_by_its_steps_and_its_ending_is_held_for_eleven_seconds(link, asker, clock):
    sent(asker, clock)
    sent(asker, clock, 'next.gcode')
    asker.ask('POST', FILES + NAME)
    assert asker.status()['printer']['state'] == 'PRINTING'
    link.step()
    job = asker.ask('GET', JOB)[1]
    assert (job['file']['name'], job['progress'], job['id']) == (NAME, 12.0, 17)
    assert asker.status()['job']['progress'] == 12.0
    assert asker.ask('POST', FILES + 'next.gcode')[0] == 409
    assert asker.ask('DELETE', FILES + NAME)[:2] == (409, REPLIES['remove_while_printing']['body'])
    link.step(), link.step()
    assert not link.step()
    clock.now += prusalink.ENDING_S - 0.1
    status = asker.status()
    assert (status['printer']['state'], 'job' in status) == ('FINISHED', False)
    assert asker.ask('GET', JOB)[0] == 204
    assert asker.ask('POST', FILES + 'next.gcode')[0] == 409
    clock.now += 0.1
    assert asker.status()['printer']['state'] == 'IDLE'
    assert asker.ask('DELETE', FILES + NAME)[0] == 204
    assert asker.ask('DELETE', FILES + NAME)[0] == 404
    assert asker.ask('POST', FILES + 'next.gcode')[0] == 204
    assert asker.ask('GET', JOB)[1]['id'] == 18


def test_a_stop_is_of_the_job_that_prints(link, asker):
    link.start_at_printer(NAME)
    assert asker.ask('DELETE', JOB + '/16')[0] == 404
    link.set_state('attention_in_a_print')
    assert asker.ask('DELETE', JOB + '/17')[:2] == (409, REPLIES['stop_refused']['body'])
    link.set_state('paused')
    assert asker.ask('DELETE', JOB + '/17')[0] == 204
    assert (asker.status()['printer']['state'], link.stopped) == ('STOPPED', [17])


def test_a_prusalink_without_its_printer(link, asker):
    link.unplug()
    said = asker.status()['printer']
    assert (said['state'], said['status_printer']['ok']) == ('ERROR', False)
    assert asker.ask('POST', FILES + NAME)[0] == 404
    link.plug()
    assert asker.status()['printer']['state'] == 'IDLE'
    link.serial = ''
    assert asker.ask('GET', '/api/version')[1]['original'] == 'Unknown printer type'
    assert asker.ask('GET', '/api/v1/info')[1]['serial'] is None
    link.starting, asker.challenge = True, {}
    assert asker.ask('GET', '/api/version')[:2] == (503, REPLIES['not_ready']['body'])


def test_every_scenario_is_of_states_there_are():
    for name in prusalink.scenario_names():
        scenario = prusalink.load_scenario(name)
        assert scenario['marked'] in ('read', 'believed', 'seen')
        assert all(step['state'] in prusalink.STATES for step in scenario['print']), name
