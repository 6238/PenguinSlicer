"""Camera pictures at the relay (camera_pictures.py; contracts/relay-caller.md, "Camera
pictures"): who may ask, what the connector is told, what the page is given, when a picture was
taken, who has seen the printer since a moment, and that a picture is nowhere but in memory."""

import base64
import json
import threading
from dataclasses import replace

import pytest

from penguin_delivery_relay import camera_pictures
from penguin_delivery_relay.printer_reading import CAMERA_OFF, Camera, camera
from service_fakes import ALEX, ALEX_ELSEWHERE, GROUP, IDLE, SAM, Bench, example, reported, same_shape

URL = 'rtsps://192.0.2.7:322/streaming/live/1'
H264 = b'\x00\x00\x00\x01\x67 made-up picture'
DATA = base64.b64encode(H264).decode()


def sharing(url=URL, state='idle', **more):
    """A snapshot whose report names the camera's address."""
    snapshot = reported(dict(IDLE, state=state, **more))
    snapshot['printer_report'] = dict(snapshot['printer_report'], ipcam={'rtsp_url': url},
                                      lights_report=[{'node': 'chamber_light', 'mode': 'on'}])
    return snapshot


class Cameras(Bench):
    def __init__(self, snapshot=None, **options):
        super().__init__(**options)
        self.paired(snapshot=snapshot or sharing())

    def ask(self, asker=ALEX):
        answer = self.relay.ask_picture(asker, self.printer_id)
        assert answer.status == 202, answer
        return answer.body['picture']

    def told(self, snapshot=None):
        """The asks the next sync's answer names."""
        return self.sync(snapshot or sharing()).get_json().get('pictures_asked')

    def post(self, picture, **body):
        return self.client.post('/printer/connector/picture', headers=self.headers(), json={
            'picture': picture, 'printer': self.printer_id, 'light': 'as_it_was', **body})

    def taken(self, picture, taken_s=2.0, **more):
        return self.post(picture, format='h264', data=DATA, taken_s=taken_s, **more)

    def fetch(self, picture, asker=ALEX):
        return self.relay.picture(asker, self.printer_id, picture)

    def look(self, asker=ALEX, wait=0.0, taken_s=0.0):
        """One whole picture given to the asker; its id."""
        picture = self.ask(asker)
        self.told()
        self.clock.advance(wait)
        assert self.taken(picture, taken_s).status_code == 204
        assert self.fetch(picture, asker).status == 200
        return picture

    def shown(self, asker=ALEX):
        return self.relay.printers(asker).body['printers'][0]['camera']


@pytest.fixture
def bench():
    return Cameras()


# -- the camera's address ---------------------------------------------------------------------

@pytest.mark.parametrize('url, found', [
    (URL, Camera('rtsps', 322, '/streaming/live/1')),
    ('rtsps://192.0.2.7/streaming/live/1', Camera('rtsps', 322, '/streaming/live/1')),
    ('rtsps://[2001:db8::7]:40001/live', Camera('rtsps', 40001, '/live')),
    ('disable', CAMERA_OFF), ('', None), (None, None)])
def test_the_camera_is_read_from_the_printers_report(url, found):
    assert camera({'ipcam': {'rtsp_url': url}}) == found
    assert camera({'ipcam': {}}) is None and camera({'ipcam': 'x'}) is None and camera({}) is None


@pytest.mark.parametrize('url', ['http://192.0.2.7/x', 'rtsps://192.0.2.7:99999/x', 7,
                                 'rtsps://name:word@192.0.2.7/x', URL + '\r\nX: y'])
def test_an_address_of_another_form_is_no_camera_and_its_line_holds_no_address(url):
    lines = []
    assert camera({'ipcam': {'rtsp_url': url}}, lambda *line: lines.append(line)) is None
    assert len(lines) == 1 and '192' not in str(lines)


# -- whether a picture can be asked for --------------------------------------------------------

def test_the_printer_object_says_whether_a_picture_can_be_asked_for(bench):
    assert bench.shown() == {'can_ask': True, 'why': None}
    bench.sync(sharing('disable'))
    assert bench.shown() == {'can_ask': False, 'why': 'camera_off'}
    assert bench.relay.ask_picture(ALEX, bench.printer_id).body['code'] == 'delivery.camera_off'
    for none in (IDLE, dict(IDLE, state='unreachable', printer_report=None)):
        bench.sync(none)
        assert bench.shown() is None and not bench.relay.pictures.can_take(GROUP, bench.printer_id)
        assert bench.relay.ask_picture(ALEX, bench.printer_id).body['code'] == \
            'delivery.camera_none'


def test_an_earlier_connector_is_never_asked_and_prints_as_before(bench):
    listed = bench.agent['X-PenguinSlicer-Abilities']
    bench.agent['X-PenguinSlicer-Abilities'] = listed.replace('camera_picture,', '')
    bench.sync(sharing())
    assert bench.shown() == {'can_ask': False, 'why': 'connector_needs_restart'}
    answer = bench.relay.ask_picture(ALEX, bench.printer_id)
    assert (answer.status, answer.body['code']) == (409, 'delivery.connector_needs_restart')
    assert 'before it can take pictures' in answer.body['message']
    bench.send()
    sent = bench.sync(sharing()).get_json()
    assert sent['jobs'] and 'pictures_asked' not in sent


def test_a_connector_that_went_silent_is_said_offline(bench):
    bench.clock.advance(bench.relay.settings.online_s + 1)
    answer = bench.relay.ask_picture(ALEX, bench.printer_id)
    assert answer.body['code'] == 'delivery.connector_offline'
    assert answer.body['remedy'] == 'Start it, then take the picture again.'


def test_a_paused_print_is_no_reason_to_refuse_and_the_limit_is_the_pictures_own(bench):
    bench.sync(sharing(state='paused', file='somebody.3mf'))
    for _ in range(bench.relay.settings.pictures_per_minute):
        bench.ask()
    assert bench.relay.ask_picture(ALEX, bench.printer_id).status == 429
    assert bench.relay.ask_picture(SAM, bench.printer_id).status == 202
    bench.sync(sharing())
    bench.send()                                    # their changes a minute are untouched


@pytest.mark.parametrize('printer', ['p0000000000000000', None, 'x' * 500])
def test_a_printer_not_of_the_group_is_unknown(bench, printer):
    answer = bench.relay.ask_picture(ALEX, printer)
    assert (answer.status, answer.body['code']) == (404, 'delivery.printer_unknown')
    assert bench.relay.ask_picture(ALEX_ELSEWHERE, bench.printer_id).status == 404


# -- the whole way ----------------------------------------------------------------------------

def test_one_picture_from_the_ask_to_the_page(bench):
    picture = bench.ask()
    told = bench.told()
    assert told == [{'picture': picture, 'printer': bench.printer_id,
                     'camera': {'form': 'rtsps', 'port': 322, 'path': '/streaming/live/1'}}]
    assert bench.told() == told                     # named until it is answered
    same_shape(told, example('connector-relay/sync-answer-printers.json')['pictures_asked'])
    bench.clock.advance(4)
    assert bench.taken(picture, 1.5, light='turned_on').status_code == 204
    assert bench.told() is None
    bench.clock.advance(1)
    answer = bench.fetch(picture)
    assert answer.status == 200
    same_shape(answer.body, example('wizard-front/printer-picture.json'))
    assert answer.body == {'picture': picture, 'printer': bench.printer_id, 'format': 'h264',
                           'data': DATA, 'age_s': 3.5, 'light': 'turned_on'}
    assert bench.fetch(picture).body['code'] == 'delivery.picture_unknown'     # handed out once


def test_an_ask_ends_a_held_sync_at_once(bench):
    answers = []
    held = threading.Thread(target=lambda: answers.append(
        bench.sync(dict(sharing(), hold=True)).get_json()), daemon=True)
    held.start()
    bench.clock.wait_for_sleepers(1)
    picture = bench.ask()
    held.join(10)
    assert [a['picture'] for a in answers[0]['pictures_asked']] == [picture]


def test_no_sync_is_held_while_an_ask_waits(bench):
    """An ask made between two syncs: the next one is answered at once, though it may be held."""
    picture = bench.ask()
    before = bench.clock.calls
    answer = bench.sync(dict(sharing(), hold=True)).get_json()
    assert [a['picture'] for a in answer['pictures_asked']] == [picture]
    assert bench.clock.calls == before


def test_a_fetch_waits_for_the_picture_and_says_when_it_is_still_being_taken(bench):
    picture = bench.ask()
    bench.told()
    answers = []

    def fetching():
        page = threading.Thread(target=lambda: answers.append(bench.fetch(picture)), daemon=True)
        page.start()
        bench.clock.wait_for_sleepers(1)
        return page

    page = fetching()
    bench.clock.advance(bench.relay.settings.picture_hold_s)
    page.join(10)
    assert (answers[0].status, answers[0].body['state']) == (202, 'taking')
    page = fetching()
    bench.taken(picture)
    page.join(10)
    assert answers[1].status == 200


def test_two_users_share_one_picture_and_each_is_given_it_once(bench):
    picture = bench.ask()
    assert bench.ask(SAM) == picture and len(bench.told()) == 1
    bench.taken(picture)
    assert bench.fetch(picture).status == bench.fetch(picture, SAM).status == 200
    assert bench.fetch(picture, SAM).status == 404
    assert [line.get('shared') for line in bench.log.events('picture_asked')] == [False, True]


def test_a_picture_is_only_for_those_who_asked(bench):
    picture = bench.ask()
    bench.told()
    bench.taken(picture)
    assert bench.fetch(picture, SAM).body['code'] == 'delivery.picture_unknown'
    assert bench.fetch(picture, ALEX_ELSEWHERE).status == 404
    assert bench.fetch(picture).status == 200


# -- what goes wrong -----------------------------------------------------------------------------

@pytest.mark.parametrize('word, status, code', [
    ('camera_off', 409, 'delivery.camera_off'), ('no_picture', 502, 'delivery.picture_failed'),
    ('unknown_format', 502, 'delivery.picture_format'), ('new', 502, 'delivery.picture_failed')])
def test_a_failure_reaches_the_page_with_its_reason(bench, word, status, code):
    picture = bench.ask()
    bench.told()
    assert bench.post(picture, failed=word, detail='why it failed').status_code == 204
    answer = bench.fetch(picture)
    assert (answer.status, answer.body['code']) == (status, code)
    assert 'why it failed' in answer.body['detail']
    ended = bench.log.events('picture_ended')[0]
    assert ended['outcome'] == ('fault' if word == 'new' else word)


def test_a_connector_that_does_not_answer_ends_the_ask(bench):
    picture = bench.ask()
    bench.told()
    bench.clock.advance(bench.relay.settings.picture_wait_s)
    bench.relay.tick()
    assert bench.fetch(picture).body['code'] == 'delivery.picture_failed'
    assert bench.told() is None
    assert bench.taken(picture).status_code == 204     # too late: taken, and changes nothing
    assert bench.fetch(picture).body['code'] == 'delivery.picture_failed'
    assert bench.ask() != picture


@pytest.mark.parametrize('body', [
    {'format': 'h264', 'data': 'not base64!', 'taken_s': 1},
    {'format': 'h264', 'data': base64.b64encode(b'GIF89a').decode(), 'taken_s': 1},
    {'format': 'gif', 'data': DATA, 'taken_s': 1}, {'format': 'h264', 'data': DATA},
    {'format': 'h264', 'data': DATA, 'taken_s': -1}, {'format': 'h264', 'data': DATA,
                                                      'taken_s': 1, 'light': 'blue'},
    {'format': ['h264'], 'data': DATA, 'taken_s': 1},
    {'format': 'jpeg', 'taken_s': 1,
     'data': base64.b64encode(b'\xff\xd8' + bytes(2_000_000)).decode()}])
def test_a_body_of_another_form_is_refused_and_ends_the_ask(bench, body):
    picture = bench.ask()
    bench.told()
    assert bench.post(picture, **body).status_code == 400
    assert bench.fetch(picture).body['code'] == 'delivery.picture_failed'


def test_the_largest_picture_fits_and_a_larger_request_is_refused_unread(bench):
    picture = bench.ask()
    bench.told()
    data = base64.b64encode(H264.ljust(camera_pictures.MAX_PICTURE_BYTES, b'\x01')).decode()
    assert bench.post(picture, format='h264', data=data, taken_s=1).status_code == 204
    assert bench.post(picture, data='x' * camera_pictures.MAX_REQUEST_BYTES).status_code == 413


def test_an_answer_for_no_ask_is_unknown_and_a_repeat_is_harmless(bench):
    picture = bench.ask()
    assert bench.taken(picture).status_code == 404     # never given out to this connector
    bench.told()
    assert bench.taken(picture).status_code == bench.taken(picture).status_code == 204
    for other in ('i' + '0' * 16, None, 7):
        assert bench.taken(other).status_code == 404
    assert bench.client.post('/printer/connector/picture', json={}).status_code == 401


# -- when it was taken, and who has seen the printer since --------------------------------------

def test_another_connectors_answer_is_dropped(bench):
    """A picture is taken only from the connector that was asked, of the group that asked."""
    picture = bench.ask()
    bench.told()
    [item] = bench.relay.pictures._held.values()
    body = {'picture': picture, 'printer': bench.printer_id, 'light': 'as_it_was',
            'format': 'h264', 'data': DATA, 'taken_s': 1.0}
    for group, connector in ((GROUP, 'c00000000000000ff'), ('another-group', item.connector)):
        assert bench.relay.pictures.answer(group, connector, body) is False
        assert item.outcome is None
    assert [e['why'] for e in bench.log.events('picture_dropped')] == ['unknown'] * 2
    assert bench.relay.pictures.answer(GROUP, item.connector, body) is True


def test_when_a_picture_was_taken_is_the_giving_out_and_the_connectors_count(bench):
    """The moment is the connector's capture on the relay's clock: not the ask, which waited 9 s
    for a sync, nor the answer's arrival 30 s later."""
    asked = bench.clock.now()
    picture = bench.ask()
    bench.clock.advance(9)
    bench.told()
    given_out = bench.clock.now()
    bench.clock.advance(5)
    bench.told()                                    # named again: the first time counts
    bench.clock.advance(25)
    bench.taken(picture, 3.25)
    bench.fetch(picture)
    given = bench.relay.pictures.given_after(GROUP, bench.printer_id, ALEX.user_key, 0)
    assert given == camera_pictures.Given(picture, asked, given_out + 3.25)


def test_a_count_that_runs_ahead_never_puts_a_picture_in_the_future(bench):
    bench.look(taken_s=5000)
    given = bench.relay.pictures.given_after(GROUP, bench.printer_id, ALEX.user_key, 0)
    assert given.taken_at == bench.clock.now()


def test_who_has_seen_the_printer_since_a_moment(bench):
    after = bench.relay.pictures.given_after
    who = (GROUP, bench.printer_id, ALEX.user_key)
    assert after(*who, 0) is None
    first = bench.look()
    bench.clock.advance(30)
    paused = bench.clock.now()
    assert after(*who, paused) is None and after(*who, 0).picture == first
    second = bench.look(wait=5, taken_s=4)
    assert after(*who, paused) == camera_pictures.Given(second, paused, paused + 4)
    assert after(*who, paused, picture=second) and after(*who, paused, picture=first) is None
    assert after(*who, paused + 4) is None            # asked for before that moment
    given = bench.relay.pictures.given
    assert given(*who, second).asked_at == paused
    assert given(GROUP, bench.printer_id, SAM.user_key, second) is None
    assert given(*who, None) is None
    # Not somebody else, not another printer, not another group.
    assert after(GROUP, bench.printer_id, SAM.user_key, 0) is None
    assert after(GROUP, 'p' + '0' * 16, ALEX.user_key, 0) is None
    assert after(ALEX_ELSEWHERE.group, bench.printer_id, ALEX.user_key, 0) is None


def test_asking_or_failing_is_not_having_seen(bench):
    after = bench.relay.pictures.given_after
    who = (GROUP, bench.printer_id, ALEX.user_key)
    picture = bench.ask()
    bench.told()
    assert after(*who, 0) is None
    bench.taken(picture)
    assert after(*who, 0) is None                     # come, and not fetched yet
    bench.fetch(picture)
    assert after(*who, 0)
    failed = Cameras()
    picture = failed.ask()
    failed.told()
    failed.post(picture, failed='no_picture')
    failed.fetch(picture)
    assert failed.relay.pictures.given_after(GROUP, failed.printer_id, ALEX.user_key, 0) is None


def test_a_time_of_day_set_back_makes_no_earlier_picture_seem_later(bench):
    """A picture asked for, the server's time of day set back an hour, then a pause: the picture
    was asked for before it. One asked for after it counts."""
    who, ran = (GROUP, bench.printer_id, ALEX.user_key), [50.0]
    bench.clock.steady = lambda: ran[0]
    old = bench.look()
    waiting = bench.ask()
    ran[0] += 5
    bench.clock.advance(-3595)
    pause = bench.clock.now()
    assert bench.relay.pictures.given_after(*who, pause) is None
    assert bench.relay.pictures.given(*who, old).asked_at == pause - 5
    bench.told()
    bench.taken(waiting)
    assert bench.fetch(waiting).status == 200
    assert bench.relay.pictures.given_after(*who, pause) is None
    ran[0] += 1
    bench.clock.advance(1)
    assert bench.relay.pictures.given_after(*who, pause) is None
    assert bench.look() == bench.relay.pictures.given_after(*who, pause).picture


def test_it_is_forgotten_in_time_and_at_a_restart(bench):
    who = (GROUP, bench.printer_id, ALEX.user_key)
    bench.look()
    bench.clock.advance(bench.relay.settings.picture_given_s - 1)
    assert bench.relay.pictures.given_after(*who, 0)
    assert bench.restarted().relay.pictures.given_after(*who, 0) is None
    bench.clock.advance(1)
    assert bench.relay.pictures.given_after(*who, 0) is None
    bench.relay.tick()
    assert not bench.relay.pictures._given


# -- in memory only ------------------------------------------------------------------------------

def test_a_picture_nobody_fetched_is_dropped(bench):
    picture = bench.ask()
    bench.told()
    bench.taken(picture)
    bench.clock.advance(bench.relay.settings.picture_kept_s)
    bench.relay.tick()
    assert not bench.relay.pictures._held
    assert bench.log.events('picture_dropped')[0]['why'] == 'never_fetched'
    assert bench.fetch(picture).status == 404


def test_the_oldest_goes_when_too_many_are_held(bench, monkeypatch):
    monkeypatch.setattr(camera_pictures, 'MAX_HELD', 2)
    kept = []
    for _ in range(3):
        kept.append(bench.ask())
        bench.told()
        bench.taken(kept[-1])
    assert list(bench.relay.pictures._held) == kept[1:]
    assert bench.log.events('picture_dropped')[0]['why'] == 'too_many'


def test_the_limit_holds_as_pictures_come_with_no_new_ask(bench, monkeypatch):
    """Pictures of many printers, all asked for before the first came: the one that came first
    goes, whichever was asked for first, and no ask still waited for."""
    monkeypatch.setattr(camera_pictures, 'MAX_HELD', 2)
    pictures, held = bench.relay.pictures, []
    first = bench.ask()
    for n in range(4):
        item = replace(pictures._held[first], id=f'i{n:016x}', printer=f'p{n:016x}')
        pictures._held[item.id] = item
        held.append(item)
    for n in (2, 0, 1):
        bench.clock.advance(1)
        pictures._end(held[n], 'taken', data=DATA, size=9, taken_at=bench.clock.now(), taken_s=1.0)
        assert sum(p.data is not None for p in pictures._held.values()) <= 2
    assert set(pictures._held) == {first, held[0].id, held[1].id, held[3].id}
    assert [e['picture'] for e in bench.log.events('picture_dropped')] == [held[2].id]


def test_no_record_and_no_line_holds_a_picture(bench):
    bench.look()
    picture = bench.ask()
    bench.told()
    bench.taken(picture)
    assert DATA not in json.dumps(bench.log, default=str)
    assert all(DATA.encode() not in record for record in bench.store.records.values())
    asked, ended, given = (bench.log.events(name)[0] for name in (
        'picture_asked', 'picture_ended', 'picture_given'))
    assert asked['user_name'] == ALEX.user_name and ended['outcome'] == 'taken'
    assert ended['bytes'] == len(H264) and given['picture'] == asked['picture']


def test_a_user_who_joins_a_picture_asked_for_before_a_pause_has_not_looked_since(bench):
    picture = bench.ask()
    bench.clock.advance(3)
    paused = bench.clock.now()
    assert bench.relay.ask_picture(SAM, bench.printer_id).body['picture'] == picture
    bench.told()
    bench.clock.advance(5)
    bench.taken(picture, 4)                           # taken after the pause, asked for before
    bench.fetch(picture, SAM)
    after = bench.relay.pictures.given_after
    assert after(GROUP, bench.printer_id, SAM.user_key, paused) is None
    assert after(GROUP, bench.printer_id, SAM.user_key, paused - 3).taken_at > paused
