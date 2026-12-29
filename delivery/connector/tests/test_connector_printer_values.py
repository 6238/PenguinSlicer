"""What the connector believes or knows of a printer, held to `fixtures/printer-values.json`:
every message whole, as it is published, and the limits, waits and names its connections, its
light and its camera go by. The Rust connector's test of the same name for its
`src/printer_values.rs` holds it to the same file, so a finding at a printer changes one line in
the file, one in each connector, and the simulated printer. Which values were seen and which are
believed is marked in `src/printer_values.rs`."""

import json
import os

import paho.mqtt.client as paho_mqtt
import pytest

from penguin_delivery_connector import (camera_pictures, camera_reader, chamber_light,
                                        connection_check, observe, printer, run_loop, warning_answer)

from connector_fakes import FIXTURES, FakeBambuPrinter, FakePaho

FILE = os.path.join(FIXTURES, 'printer-values.json')
NAME = 'part-j0123abc.gcode.3mf'
SEQUENCE = 100_000_001


def published(act, *, start_address='store'):
    """What `act(link)` publishes: one message on the printer's topic, with its quality of
    service."""
    made = []

    def factory(*args):
        made.append(FakeBambuPrinter(*args))
        return made[-1]

    link = printer.PrinterLink('192.0.2.1', 'SERIAL', 'code', printer_factory=factory)
    link.take_family({'start_address': start_address})
    link._sequence = SEQUENCE - 1
    link.connect()
    act(link)
    ((topic, payload, qos),) = made[-1].mqtt_client._client.published
    assert topic == 'device/SERIAL/request'
    return {'qos': qos, 'message': json.loads(payload)}


def of_a_check():
    """The request for a whole report of the connection check."""
    client = FakePaho()
    client.subscribe = lambda topic: None
    client.loop = lambda timeout: paho_mqtt.MQTT_ERR_CONN_LOST
    connection_check.MqttSession(client).first_message('SERIAL', 0)
    ((_topic, payload, qos),) = client.published
    return {'qos': qos, 'message': json.loads(payload)}


def camera_logins():
    """The schemes of a login, the one taken when a camera offers all first."""
    camera = object.__new__(camera_reader._Camera)
    camera._code = 'code'
    offers = ['Basic realm="r"', 'Digest realm="r", nonce="n"']
    taken = []
    while offers:
        scheme = camera._login_for(offers)('DESCRIBE', 'rtsps://camera').split()[0]
        taken.append(scheme)
        offers = [offer for offer in offers if not offer.startswith(scheme)]
    return taken


def ours():
    """This connector's values in the form of the file."""
    def start(at):
        return published(lambda link: link.start(NAME), start_address=at)

    def warning(answer):
        return published(lambda link: link.answer_warning(warning_answer.COMMANDS[answer],
                                                          83_902_496, '123456789'))

    lights = chamber_light.LIGHTS
    paho = paho_mqtt.Client(paho_mqtt.CallbackAPIVersion.VERSION2)
    return {
        'messages': {
            # From another filament source: test_connector_filament_source.py.
            'start': start('store'),
            'stop': published(lambda link: link.stop()),
            'warning_try_again': warning('try_again'),
            'warning_ignore': warning('ignore'),
            'light_on': published(lambda link: link.switch_light(lights[0], chamber_light.ON)),
            'light_off': published(lambda link: link.switch_light(lights[1], chamber_light.OFF)),
            'whole_report_question': published(lambda link: link._publish_pushall()),
            'whole_report_question_of_a_check': of_a_check(),
            'model_question': published(lambda link: link._ask_model()),
        },
        'commands': {
            'start_url_at_sdcard': start('sdcard')['message']['print']['url'],
            'publish_limit_s': printer.STOP_PUBLISH_LIMIT_S,
            'first_sequence': printer.STOP_SEQUENCE_FROM,
            'replies_kept': printer.STOP_ANSWERS_KEPT,
            'reply_text_limit': printer.ANSWER_TEXT_LIMIT,
        },
        'model_answer': printer.MODEL_ANSWER,
        'connections': {
            'status_port': observe.STATUS_PORT,
            'file_port': observe.FILE_PORT,
            'report_topic': connection_check.report_topic('SERIAL'),
            'request_topic': connection_check.request_topic('SERIAL'),
            'user': connection_check.USER,
            'access_refused': sorted(printer.ACCESS_REFUSED),
            # The printer library's own, or its MQTT client's.
            'connect_limit_s': paho.connect_timeout,
            'keep_alive_s': paho.keepalive,
            'first_reconnect_s': paho._reconnect_min_delay,
            'most_reconnect_s': paho._reconnect_max_delay,
            'file_port_silence_s': printer.UPLOAD_SOCKET_TIMEOUT,
            'announced_port': printer.DISCOVERY_PORT,
            'announced_group': printer.DISCOVERY_GROUP,
        },
        'reports': {
            'whole_report_s': float(printer.WHOLE_REPORT_SECONDS),
            'fresh_report_s': run_loop.FRESH_REPORT_SECONDS,
            'warning_report_s': float(run_loop.WARNING_REPORT_SECONDS),
        },
        'light': {
            'lights': list(lights),
            'on_s': chamber_light.LIGHT_ON_S,
            'settle_s': chamber_light.SETTLE_S,
            'off_s': chamber_light.LIGHT_OFF_S,
            'again_s': chamber_light.AGAIN_S,
            'owed_s': chamber_light.OWED_S,
            'tries': chamber_light.TRIES,
        },
        'camera': {
            'form': camera_pictures.FORM,
            'format': camera_reader.FORMAT,
            'logins': camera_logins(),
            'picture_wait_s': camera_reader.PICTURE_WAIT_S,
            'max_picture_bytes': camera_reader.MAX_PICTURE_BYTES,
        },
    }


def test_the_values_are_those_of_the_file():
    with open(FILE, encoding='utf-8') as handle:
        file = json.load(handle)
    values = ours()
    assert list(values) == list(file)
    for part, of_file in file.items():
        assert list(values[part]) == list(of_file), part
        for name, value in of_file.items():
            # As texts, so that the order of a message's fields counts too.
            assert json.dumps(values[part][name]) == json.dumps(value), f'{part}.{name}'


def test_the_same_user_and_ports_everywhere():
    """The values this connector holds more than once."""
    assert connection_check.USER == camera_reader.USER
    assert ((connection_check.MQTT_PORT, connection_check.FTPS_PORT)
            == (observe.STATUS_PORT, observe.FILE_PORT))
