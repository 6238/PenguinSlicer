"""The start as the connector's own message (docs/specs/2026-12-15-other-bambu-models-design-details.md,
"The start", "The notes for a believed model"): published on the library's command topic as
the stop is, its fields the H2S's as recorded at the real H2S but `url`, `file:///sdcard/<name>`
for a family whose `start_address` is `sdcard` (claim) and `ftp:///<name>` for `store` (seen);
its answer read as the stop's is and passed on in the acknowledgement (`start_answer`); the
file uploaded into the family's `upload_folder`; and, for a model whose standing is
`believed`, the model's answer, the start as published, its answer and the listing's entry of
the file sent, each a note at level `info`."""

import json
import os

from penguin_delivery_connector import printer as pr
from penguin_delivery_connector import telemetry as tm
from simulator.printer import load_scenario

from connector_fakes import FakeBambuPrinter, FakeClock, FakeMqtt

NAME = 'part-j8f3a2c1.gcode.3mf'
JOB_ID = 'j8f3a2c1'
H2S_FAMILY = {'standing': 'seen', 'start_address': 'store', 'upload_folder': '',
              'whole_report_every_s': 3, 'reports': 'whole'}
P1_FAMILY = {'standing': 'believed', 'start_address': 'sdcard', 'upload_folder': '',
             'whole_report_every_s': 300, 'reports': 'changes'}
ANSWER_ONLY = ('err_code', 'is_from_mqtt', 'reason', 'result')


def link(family=None, factory=FakeBambuPrinter, **kwargs):
    made = pr.PrinterLink('10.0.0.42', '01P00A', 'secret-code-1', printer_factory=factory,
                          clock=FakeClock(), **kwargs)
    made.connect()
    if family is not None:
        made.take_family(family)
    return made


def published(one):
    return [(topic, json.loads(payload), qos)
            for topic, payload, qos in one._printer.mqtt_client._client.published]


def recorded_start():
    """The H2S's echo of the start PenguinSlicer sent it on Sat 2026-12-05, from the scenario
    cut from the log, without the fields only an answer carries."""
    scenario = load_scenario('first_print_at_the_h2s')
    for entry in scenario['messages_after_start']:
        part = entry['message'].get('print') or {}
        if part.get('command') == 'project_file':
            return {key: value.replace('{file}', NAME) if isinstance(value, str) else value
                    for key, value in part.items() if key not in ANSWER_ONLY}
    raise AssertionError('the recorded start is not in the scenario')


def test_the_h2ss_start_is_field_for_field_the_one_recorded():
    one = link(H2S_FAMILY)
    assert one.start(NAME) is True
    topic, message, qos = published(one)[-1]
    assert topic == one._printer.mqtt_client.command_topic and qos == 0
    assert message == {'print': recorded_start()}


def test_a_start_names_the_build_plate_it_is_given():
    one = link(H2S_FAMILY)
    one.start(NAME, build_plate='supertack_plate')
    _topic, message, _qos = published(one)[-1]
    assert message == {'print': dict(recorded_start(), bed_type='supertack_plate')}


def test_with_no_family_named_the_start_is_the_h2ss():
    one = link()
    one.start(NAME)
    assert published(one)[-1][1] == {'print': recorded_start()}


def test_the_url_follows_the_start_address():
    one = link(P1_FAMILY)
    one.start(NAME)
    start = published(one)[-1][1]['print']
    assert start['url'] == f'file:///sdcard/{NAME}'
    assert start['file'] == NAME
    one.take_family(H2S_FAMILY)
    one.start(NAME)
    assert published(one)[-1][1]['print']['url'] == f'ftp:///{NAME}'


def test_an_ams_slot_names_its_place_in_the_start():
    one = link(H2S_FAMILY)
    one.start(NAME, {'kind': 'ams', 'unit': 1, 'slot': 3})
    start = published(one)[-1][1]['print']
    assert (start['use_ams'], start['ams_mapping']) == (True, [7])


def test_a_start_that_did_not_leave_may_still_go_and_with_no_connection_none_went():
    one = link(H2S_FAMILY)
    one._printer.mqtt_client._client.publish_outcome = 'never'
    # It may still leave: the run loop lets the printer's own report decide.
    try:
        one.start(NAME)
    except RuntimeError as e:
        assert 'did not leave' in str(e)
    else:
        raise AssertionError('a start that did not leave in time raises')
    one._printer.mqtt_client._client.publish_outcome = 'published'
    one._printer.connected = False
    assert one.start(NAME) is False
    unconnected = pr.PrinterLink('10.0.0.42', '01P00A', 'secret-code-1')
    try:
        unconnected.start(NAME)
    except RuntimeError as e:
        assert 'not connected' in str(e)
    else:
        raise AssertionError('a start before connecting says so')


# -- the start's answer -------------------------------------------------------------------------

class Hooked(FakeBambuPrinter):
    def __init__(self, *a):
        super().__init__(*a)
        self.mqtt_client = FakeMqtt()


def answer(result, reason, **more):
    return json.dumps({'print': {'command': 'project_file', 'result': result,
                                 'reason': reason, 'sequence_id': '10000000',
                                 **more}}).encode()


def test_the_starts_answer_is_kept_for_its_job():
    one = link(H2S_FAMILY, factory=Hooked)
    mqtt = one._printer.mqtt_client
    mqtt.delivers(answer('SUCCESS', 'SUCCESS'))         # before any start: not ours
    assert one.start_answer(JOB_ID) is None
    one.start(NAME)
    mqtt.delivers(answer('SUCCESS', 'SUCCESS', err_code=0))
    assert one.start_answer(JOB_ID) == {'command': 'project_file', 'result': 'SUCCESS',
                                        'reason': 'SUCCESS'}
    assert one.start_answer('j00000000') is None


def test_a_refused_verification_is_passed_on_as_heard_each_text_cut():
    one = link(H2S_FAMILY, factory=Hooked)
    one.start(NAME)
    one._printer.mqtt_client.delivers(answer('failed', 'mqtt message verify failed'))
    assert one.start_answer(JOB_ID) == {'command': 'project_file', 'result': 'failed',
                                        'reason': 'mqtt message verify failed'}
    one._printer.mqtt_client.delivers(answer('x' * 200, None))
    kept = one.start_answer(JOB_ID)
    assert kept == {'command': 'project_file', 'result': 'x' * pr.ANSWER_TEXT_LIMIT}


def test_a_new_start_forgets_the_last_starts_answer():
    one = link(H2S_FAMILY, factory=Hooked)
    one.start(NAME)
    one._printer.mqtt_client.delivers(answer('SUCCESS', 'SUCCESS'))
    one.start('other-j11111111.gcode.3mf')
    assert one.start_answer('j11111111') is None
    assert one.start_answer(JOB_ID) is None


# -- the upload folder ---------------------------------------------------------------------------

def sliced(tmp_path):
    path = os.path.join(tmp_path, 'local.gcode.3mf')
    with open(path, 'wb') as fh:
        fh.write(b'sliced bytes' * 100)
    return path


def test_the_file_goes_into_the_familys_upload_folder_and_is_listed_and_removed_there(tmp_path):
    one = link({**P1_FAMILY, 'upload_folder': 'models/'})
    one.upload(sliced(tmp_path), NAME)
    assert f'models/{NAME}' in one._printer.files
    assert one.remote_size(NAME) == 1200
    assert one.delete(NAME)[0] == pr.REMOVED
    assert one._printer.deleted == [f'models/{NAME}']


def test_the_h2s_uploads_to_the_root_as_before(tmp_path):
    one = link(H2S_FAMILY)
    one.upload(sliced(tmp_path), NAME)
    assert NAME in one._printer.files


# -- the notes for a believed model ----------------------------------------------------------

def noting(one):
    notes = []
    one.on_note = lambda kind, text, **fields: notes.append((kind, text, fields))
    return notes


def test_a_believed_model_notes_the_start_its_answer_and_the_listing_entry(tmp_path):
    one = link(P1_FAMILY, factory=Hooked)
    one._printer.files['someone-else.gcode.3mf'] = b'x'
    notes = noting(one)
    one.upload(sliced(tmp_path), NAME)
    one.start(NAME)
    one._printer.mqtt_client.delivers(answer('SUCCESS', 'SUCCESS'))
    kinds = [kind for kind, _text, _fields in notes]
    assert kinds == ['believed_model_listing', 'believed_model_start',
                     'believed_model_start_answer']
    listing = notes[0][2]['entry']
    assert NAME in listing and 'someone-else' not in listing
    start = json.loads(notes[1][2]['message'])
    assert start['print']['url'] == f'file:///sdcard/{NAME}'
    assert notes[2][2] == {'result': 'SUCCESS', 'reason': 'SUCCESS'}


def test_a_believed_models_answer_to_the_model_question_is_noted_whole():
    one = link(None, factory=Hooked)
    notes = noting(one)
    said = {'info': {'command': 'get_version', 'sequence_id': '0',
                     'module': [{'name': 'ota', 'product_name': 'Bambu Lab P1S',
                                 'sw_ver': '01.08.02.00', 'note': 'secret-code-1'}]}}
    one._printer.mqtt_client.delivers(json.dumps(said).encode())
    assert notes == []                       # the family is not yet named
    one.take_family(P1_FAMILY)
    assert [kind for kind, _t, _f in notes] == ['believed_model_answer']
    text = notes[0][2]['answer']
    assert 'Bambu Lab P1S' in text and '01.08.02.00' in text
    assert 'secret-code-1' not in text and '[access code]' in text
    one.take_family(P1_FAMILY)               # once for each answer
    assert len(notes) == 1


def test_a_seen_model_notes_nothing(tmp_path):
    one = link(H2S_FAMILY, factory=Hooked)
    notes = noting(one)
    one.upload(sliced(tmp_path), NAME)
    one.start(NAME)
    one._printer.mqtt_client.delivers(answer('SUCCESS', 'SUCCESS'))
    assert notes == []


def test_the_notes_are_of_the_note_event_at_level_info():
    level, _before, _names = tm.EVENTS[tm.NOTE]
    assert level == 'info'
    for kind in ('believed_model_answer', 'believed_model_start',
                 'believed_model_start_answer', 'believed_model_listing'):
        assert kind not in tm.EVENTS and tm.WORD_RE.fullmatch(kind)


def test_a_noter_that_raises_never_stops_the_start():
    one = link(P1_FAMILY, factory=Hooked)

    def boom(*a, **k):
        raise RuntimeError('no')

    one.on_note = boom
    assert one.start(NAME) is True
