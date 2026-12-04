"""Review 4, defect 5: the pieces of "Try it on one machine" that the suites can check
without sockets: the relay on its own, the printer ports in the connector's configuration,
and `pair --printer-ports`."""

import io
import os

import pytest

from penguin_delivery_connector import __main__ as cli
from penguin_delivery_connector import config as cfg

from service_fakes import AGENT, Clock
from together import relay_server


def test_the_relay_on_its_own_pairs_over_plain_http_and_names_the_sample(tmp_path):
    """The contract's Relay behind the stand-in caller, in development mode: a connector's
    offer over plain HTTP, the code typed through the page's request, the token collected;
    the relay's lines on the terminal, and no pairing code among them."""
    out = io.StringIO()
    sample = tmp_path / 'part.gcode.3mf'
    sample.write_bytes(b'3mf')
    caller = relay_server.build(str(tmp_path / 'state'), str(sample), out=out, clock=Clock())
    caller.relay._started_at = caller.clock.now()
    client = caller.relay.connector_app.test_client()
    offer = {'code': '7K3MQ9XW', 'connector': 'd0123456789abcdef', 'printer_name': 'Sim'}
    assert client.post('/printer/connector/pair', json=offer, headers=AGENT).status_code == 404
    page = __import__('werkzeug.test', fromlist=['Client']).Client(caller.app)
    assert page.post('/api/printer/pairing', json={'code': '7K3M-Q9XW'}).status_code == 201
    answer = client.post('/printer/connector/pair', json=offer, headers=AGENT)
    assert answer.status_code == 200 and answer.get_json()['token']
    idle = {'state': 'idle', 'file': '', 'printer': {'model': 'H2S', 'name': 'Sim'}}
    headers = dict(AGENT, Authorization=f"Bearer {answer.get_json()['token']}")
    assert client.post('/printer/connector/sync', json=idle, headers=headers).status_code == 200
    sent = page.post('/api/printer/deliveries', json={'slice': 'sample'})
    assert sent.status_code == 202
    lines = out.getvalue()
    assert 'relay connector_request route=pair status=404' in lines
    assert 'relay token_collected' in lines
    assert '7K3MQ9XW' not in lines and '7K3M-Q9XW' not in lines


def test_the_relay_on_its_own_listens_until_stopped_and_removes_its_scratch_state(
        tmp_path, monkeypatch):
    """`main`: a scratch folder for the records, removed at the stop; the address said."""
    made = []

    class Server:
        server_port = 43210

        def serve_forever(self):
            raise KeyboardInterrupt

        def server_close(self):
            made.append('closed')

    monkeypatch.setattr(relay_server, 'make_server', lambda *a, **k: Server())
    monkeypatch.setattr(relay_server, 'RealClock', lambda _now: Clock())
    monkeypatch.setattr(relay_server.tempfile, 'mkdtemp',
                        lambda prefix: str(tmp_path / 'scratch'))
    monkeypatch.setattr(relay_server.StandInCaller, 'start', lambda self: self)
    out = io.StringIO()
    assert relay_server.main(['--port', '0'], out=out) == 0
    assert 'relay listening at http://127.0.0.1:43210' in out.getvalue()
    assert out.getvalue().rstrip().endswith('stopped')
    assert made == ['closed'] and not (tmp_path / 'scratch').exists()


@pytest.mark.parametrize('text,expected', [(None, (0, 0)), ('', (0, 0)),
                                           ('18883,18990', (18883, 18990)),
                                           (' 1 , 65535 ', (1, 65535))])
def test_printer_ports_are_read(text, expected):
    assert cli.parse_printer_ports(text) == expected


@pytest.mark.parametrize('text', ['18883', '1,2,3', 'a,b', '0,990', '8883,70000', '-1,2'])
def test_bad_printer_ports_are_refused(text):
    with pytest.raises(ValueError, match='MQTT,FTPS'):
        cli.parse_printer_ports(text)


def test_pair_refuses_bad_printer_ports_before_asking_anything(tmp_path):
    out = io.StringIO()
    args = cli.build_parser().parse_args(['pair', '--home', str(tmp_path),
                                          '--backend', 'https://example.test',
                                          '--printer-ports', 'nonsense'])
    assert cli.cmd_pair(args, ask=lambda: pytest.fail('asked'), out=out) == 2
    assert '--printer-ports takes two port numbers' in out.getvalue()


def test_printer_ports_are_kept_in_the_configuration_only_when_set(tmp_path):
    path = os.path.join(tmp_path, 'config.toml')
    cfg.save_config(cfg.ConnectorConfig(printer_ip='127.0.0.1', path=path))
    with open(path, encoding='utf-8') as fh:
        assert 'port' not in fh.read()
    assert cfg.load_config(path).printer_ports() is None
    cfg.save_config(cfg.ConnectorConfig(printer_ip='127.0.0.1', printer_mqtt_port=18883,
                                     printer_ftps_port=18990, path=path))
    assert cfg.load_config(path).printer_ports() == {'mqtt': 18883, 'ftps': 18990}


def test_a_hand_edited_port_that_is_not_a_port_is_the_printers_own(tmp_path):
    path = os.path.join(tmp_path, 'config.toml')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write('printer_ip = "127.0.0.1"\nprinter_mqtt_port = "18883"\n'
                 'printer_ftps_port = 99999\n')
    assert cfg.load_config(path).printer_ports() is None
