"""The tool that reads the printer messages in a log folder (`make printer-messages` and
`make printer-messages-secret`), on a small log folder each test writes."""
import base64
import importlib.util
import io
import json
import os

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts',
                      'printer_messages.py')
spec = importlib.util.spec_from_file_location('printer_messages', SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

CODE = '40917253'
CONNECTOR = 'd3f8a61c09b27e450'


def entry(seq, at, message=None, *, connector=CONNECTOR, boot='b71c0e2a', size=None,
          raw=None, found=False, left_out=None):
    fields = {'time': at, 'component': 'connector', 'event': 'printer_message',
              'connector': connector, 'group': '61a9c0d2e4b7f80012345678', 'boot': boot,
              'seq': seq, 'connector_time': at}
    if left_out is not None:
        fields['unchanged_left_out'] = left_out
    if raw is not None:
        fields['raw_base64'] = base64.b64encode(raw).decode('ascii')
        fields['bytes'] = size if size is not None else len(raw)
    else:
        fields['message'] = message
        fields['bytes'] = size if size is not None else len(json.dumps(message))
    if found:
        fields['access_code_found'] = True
    return json.dumps(fields)


def write_log(root, name, lines):
    path = os.path.join(root, *name.split('/'))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(''.join(line + '\n' for line in lines))
    return path


def run(argv, environ=None):
    out, err = io.StringIO(), io.StringIO()
    code = tool.main(argv, environ=environ or {}, out=out, err=err)
    return code, out.getvalue(), err.getvalue()


def tray(kind):
    return {'print': {'ams': {'ams': [{'tray': [{'tray_type': kind}, {'tray_type': 'PETG'}]}]}}}


def test_the_summary_lists_each_key_path_once_with_its_count(tmp_path):
    write_log(str(tmp_path), '2026/11/28/181200-0a1b2c3d.jsonl', [
        entry(1, '2026-11-28T18:12:41.204Z', tray('PLA')),
        entry(2, '2026-11-28T18:12:42.204Z', tray('PLA')),
        entry(3, '2026-11-28T18:12:43.204Z',
              {'print': {'gcode_state': 'RUNNING', 'stg_cur': 2, 'print_error': 0}}),
        entry(1, '2026-11-28T18:12:44.000Z', {'print': {'gcode_state': 'IDLE'}},
              connector='other0000000000000'),
    ])
    code, out, err = run(['summary', str(tmp_path), '--connector', CONNECTOR])
    assert code == 0, err
    assert 'other0000000000000' not in out
    assert f'connector {CONNECTOR}: 3 printer messages' in out
    lines = [line for line in out.splitlines()
             if line.strip().startswith('print.ams.ams[].tray[].tray_type ')]
    assert len(lines) == 1
    assert ' 2 messages' in lines[0] and '"PLA"' in lines[0]
    assert 'print.gcode_state: "RUNNING"' in out
    assert 'print.stg_cur: 2' in out
    assert 'print.print_error: 0' in out
    long = 'x' * 100
    write_log(str(tmp_path), '2026/11/28/181300-0a1b2c3e.jsonl', [
        entry(4, '2026-11-28T18:13:00.000Z', {'print': {'subtask_name': long}})])
    _, out, _ = run(['summary', str(tmp_path)])
    example = [line for line in out.splitlines() if 'print.subtask_name ' in line][0]
    assert json.dumps(long)[:60] in example and json.dumps(long)[:61] not in example


def test_the_summary_gives_the_total_the_connector_left_out_as_unchanged(tmp_path):
    write_log(str(tmp_path), '2026/12/05/194700-0a1b2c3d.jsonl', [
        entry(1, '2026-12-05T19:47:50.000Z', {'print': {'gcode_state': 'FINISH'}}),
        entry(2, '2026-12-05T19:48:50.000Z', {'print': {'gcode_state': 'FINISH'}},
              left_out=59),
        entry(3, '2026-12-05T19:48:51.000Z', {'print': {'gcode_state': 'IDLE'}}, left_out=1),
    ])
    code, out, err = run(['summary', str(tmp_path)])
    assert code == 0, err
    assert '  left out as unchanged by the connector: 60 printer messages\n' in out


def test_the_summary_gives_each_hours_bytes_idle_and_printing_apart_and_the_peak_rate(tmp_path):
    write_log(str(tmp_path), '2026/11/28/180000-0a1b2c3d.jsonl', [
        entry(1, '2026-11-28T18:10:00.000Z', {'print': {'gcode_state': 'IDLE'}}, size=100),
        entry(2, '2026-11-28T18:20:00.000Z', {'print': {'wifi_signal': '-40dBm'}}, size=50),
        entry(3, '2026-11-28T18:59:00.000Z', {'print': {'gcode_state': 'FINISH'}}, size=10),
        entry(4, '2026-11-28T19:00:01.100Z', {'print': {'gcode_state': 'RUNNING'}}, size=400),
        entry(5, '2026-11-28T19:00:01.900Z', {'print': {'mc_percent': 1}}, size=20),
        entry(6, '2026-11-28T19:00:01.950Z', {'print': {'mc_percent': 2}}, size=20),
        entry(9, '2026-11-28T19:30:00.000Z', {'print': {'mc_percent': 3}}, size=20),
        entry(1, '2026-11-28T19:40:00.000Z', {'print': {'mc_percent': 4}}, boot='c0ffee00',
              size=20),
        'not json at all',
    ])
    code, out, err = run(['summary', str(tmp_path)])
    assert code == 0, err
    assert '2026-11-28T18 UTC: 3 messages, 160 bytes, idle' in out
    assert '2026-11-28T19 UTC: 5 messages, 480 bytes\n' in out
    assert 'most in one second: 3 at 2026-11-28T19:00:01Z' in out
    assert 'largest: 400 bytes, boot b71c0e2a seq 4' in out
    assert 'gap in seq: boot b71c0e2a, 7 to 8' in out
    assert 'c0ffee00' not in out.split('gap in seq')[-1]
    code, out, _ = run(['summary', str(tmp_path), '--from', '2026-11-28T19:00:00Z',
                        '--to', '2026-11-28T19:35:00Z'])
    assert code == 0 and ': 4 printer messages' in out
    code, _, err = run(['summary', str(tmp_path), '--from', 'yesterday'])
    assert code == 2 and 'yesterday' in err


def test_the_secret_search_fails_naming_the_file_and_line_and_never_prints_the_code(tmp_path):
    path = write_log(str(tmp_path), '2026/11/28/181200-0a1b2c3d.jsonl', [
        entry(1, '2026-11-28T18:12:41.204Z', {'print': {'gcode_state': 'IDLE'}}),
        json.dumps({'time': 't', 'component': 'connector', 'event': 'other', 'note': CODE}),
        entry(2, '2026-11-28T18:12:42.204Z', {'print': {'note': f'code {CODE} here'}}),
    ])
    code, out, err = run(['secret', str(tmp_path)],
                         environ={'PENGUIN_PRINTER_ACCESS_CODE': CODE})
    assert code == 1
    assert f'{path}:3' in out + err
    assert f'{path}:2' not in out + err
    assert CODE not in out + err
    clean = tmp_path / 'clean'
    write_log(str(clean), '2026/11/28/181200-0a1b2c3d.jsonl', [
        entry(1, '2026-11-28T18:12:41.204Z', {'print': {'gcode_state': 'IDLE'}})])
    code, out, err = run(['secret', str(clean)], environ={'PENGUIN_PRINTER_ACCESS_CODE': CODE})
    assert code == 0 and CODE not in out + err


def test_the_secret_search_finds_the_code_inside_a_base64_payload_in_a_key_and_as_a_number(
        tmp_path):
    path = write_log(str(tmp_path), '2026/11/28/181200-0a1b2c3d.jsonl', [
        entry(1, '2026-11-28T18:12:41.204Z', raw=b'\x00\xffpass=' + CODE.encode() + b'\x01'),
        entry(2, '2026-11-28T18:12:42.204Z', {'print': {CODE: 'x'}}),
        entry(3, '2026-11-28T18:12:43.204Z', {'print': {'n': int(CODE)}}),
        entry(4, '2026-11-28T18:12:44.204Z', {'print': {'gcode_state': 'IDLE'}}),
    ])
    code, out, err = run(['secret', str(tmp_path)],
                         environ={'PENGUIN_PRINTER_ACCESS_CODE': CODE})
    assert code == 1
    for number in (1, 2, 3):
        assert f'{path}:{number}:' in out + err
    assert f'{path}:4:' not in out + err
    assert CODE not in out + err


def test_it_lists_the_key_path_of_each_message_marked_access_code_found(tmp_path):
    path = write_log(str(tmp_path), '2026/11/28/181200-0a1b2c3d.jsonl', [
        entry(1, '2026-11-28T18:12:41.204Z',
              {'print': {'net': {'info': [{'pw': 'x [access code] y'}]}, 'k': '[access code]'}},
              found=True),
        entry(2, '2026-11-28T18:12:42.204Z', {'print': {'gcode_state': 'IDLE'}}),
    ])
    settings = tmp_path / 'settings'
    settings.mkdir()
    (settings / 'config.toml').write_text(f'access_code = "{CODE}"\n', encoding='utf-8')
    code, out, err = run(['secret', str(tmp_path), '--settings', str(settings)])
    assert code == 0, err
    assert '1 printer message carries access_code_found' in out
    assert f'{path}:1' in out
    assert 'print.k' in out and 'print.net.info[].pw' in out


def test_with_no_variable_and_no_settings_it_stops_naming_the_variable(tmp_path):
    write_log(str(tmp_path), '2026/11/28/181200-0a1b2c3d.jsonl', [
        entry(1, '2026-11-28T18:12:41.204Z', {'print': {}})])
    code, out, err = run(['secret', str(tmp_path)])
    assert code == 2 and 'PENGUIN_PRINTER_ACCESS_CODE' in err
    empty = tmp_path / 'settings'
    empty.mkdir()
    code, out, err = run(['secret', str(tmp_path), '--settings', str(empty)],
                         environ={'PENGUIN_PRINTER_ACCESS_CODE': ''})
    assert code == 2 and 'PENGUIN_PRINTER_ACCESS_CODE' in err and 'config.toml' in err


def test_lines_that_are_not_printer_messages_are_passed_over(tmp_path):
    write_log(str(tmp_path), '2026/11/28/181200-0a1b2c3d.jsonl', [
        '',
        'not json',
        '[1, 2]',
        json.dumps({'time': 't', 'component': 'front', 'event': 'printer_message'}),
        json.dumps({'time': 't', 'component': 'connector', 'event': 'telemetry'}),
        json.dumps({'component': 'connector', 'event': 'printer_message', 'connector': 'x',
                    'seq': 'one', 'connector_time': 'nonsense', 'bytes': 3}),
        entry(1, '2026-11-28T18:12:41.204Z', {'print': {'gcode_state': 'IDLE'}}),
    ])
    (tmp_path / 'notes.txt').write_text('printer_message', encoding='utf-8')
    code, out, err = run(['summary', str(tmp_path)])
    assert code == 0, err
    assert out.count('connector ') == 1 and ': 1 printer message\n' in out
    code, _, err = run(['summary', str(tmp_path / 'missing')])
    assert code == 2 and 'missing' in err


# -- `scenario`: a stretch of the log cut into a scenario of the simulated printer ----------

SERIAL = '0938AC5A1600418'
UNIT = '03C12A5B0900233'
TAG = 'A1B2C3D4E5F60718'
TRAY = '8F2D1E0C4B3A29180716253443526170'
NAME = 'bracket_v2'
OLD = 'last_weeks_gear'
ENV = {'PENGUIN_PRINTER_ACCESS_CODE': CODE}


def start_sent(at, *, connector=CONNECTOR):
    return json.dumps({'time': at, 'component': 'connector', 'event': 'start_sent',
                       'connector': connector, 'group': '61a9c0d2e4b7f80012345678',
                       'verified': True, 'boot': 'b71c0e2a', 'n': 7, 'connector_time': at,
                       'level': 'info', 'delivery': 'j8f3a2c10', 'after_gate_ms': 35})


def h2s_info():
    return {'info': {'command': 'get_version', 'module': [
        {'name': 'ota', 'sn': SERIAL, 'sw_ver': '01.02.00.00'},
        {'name': 'ams/0', 'sn': UNIT, 'sw_ver': '00.00.06.40'}]}}


def a_print(**fields):
    return {'print': {'command': 'push_status', **fields}}


def stretch(tmp_path, *, with_start=True):
    """A log folder with a stretch around a start, and lines outside it."""
    lines = [
        entry(1, '2026-11-28T18:00:00.000Z', a_print(gcode_state='IDLE')),     # before FROM
        entry(2, '2026-11-28T18:10:00.000Z', h2s_info()),
        entry(3, '2026-11-28T18:10:01.500Z', a_print(
            gcode_state='FINISH', subtask_name=OLD, gcode_file=f'{OLD}.gcode.3mf',
            ams={'ams': [{'tray': [{'tag_uid': TAG, 'tray_uuid': TRAY, 'tray_type': 'PLA'},
                                   {'tag_uid': '0000000000000000', 'tray_type': 'PETG'}]}]},
            net={'info': [{'ip': 671131840, 'mask': 16777215}]},
            ipcam={'rtsp_url': 'rtsps://192.168.1.40/streaming/live/1'},
            note='a {brace} and a dev ' + SERIAL)),
        entry(3, '2026-11-28T18:10:01.500Z', a_print(gcode_state='FINISH',
                                                       subtask_name=OLD)),  # written twice
        entry(1, '2026-11-28T18:10:02.000Z', a_print(gcode_state='IDLE'),
              connector='other0000000000000'),
        entry(4, '2026-11-28T18:10:04.000Z', raw=b'\x00\xffnot json'),
    ]
    if with_start:
        lines.append(start_sent('2026-11-28T18:10:05.000Z'))
        lines.append(start_sent('2026-11-28T18:10:05.500Z', connector='other0000000000000'))
    lines += [
        entry(5, '2026-11-28T18:10:07.250Z', a_print(
            gcode_state='PREPARE', subtask_name=NAME,
            gcode_file=f'/data/{NAME}.gcode.3mf', mc_percent=0)),
        entry(6, '2026-11-28T18:10:08.000Z', a_print(gcode_state='RUNNING', mc_percent=1)),
        entry(7, '2026-11-28T19:00:00.000Z', a_print(gcode_state='FINISH')),  # after TO
    ]
    write_log(str(tmp_path / 'log'), '2026/11/28/180000-0a1b2c3d.jsonl', lines)
    return str(tmp_path / 'log')


def cut(tmp_path, log, *extra, environ=ENV):
    out = str(tmp_path / 'cut.json')
    result = run(['scenario', log, '--connector', CONNECTOR,
                  '--from', '2026-11-28T18:05:00Z', '--to', '2026-11-28T18:30:00Z',
                  '--out', out, '--serial', SERIAL, *extra], environ=environ)
    return result, out


def read(out):
    with open(out, encoding='utf-8') as fh:
        return fh.read()


def test_the_serial_is_nowhere_in_the_scenario_and_each_unit_and_spool_gets_a_made_up_one(
        tmp_path):
    (code, printed, err), out = cut(tmp_path, stretch(tmp_path))
    assert code == 0, err
    text = read(out)
    for real in (SERIAL, UNIT, TAG, TRAY):
        assert real not in text and real not in printed
    scenario = json.loads(text)
    assert scenario['source'] == 'from the log'
    info = scenario['messages_before_start'][0]['message']['info']['module']
    assert info[0]['sn'] == '{serial}'
    assert info[1]['sn'] not in ('{serial}', UNIT) and info[1]['sn']
    trays = scenario['messages_before_start'][1]['message']['print']['ams']['ams'][0]['tray']
    assert trays[0]['tag_uid'] not in (TAG, '') and trays[0]['tray_uuid'] not in (TRAY, '')
    assert trays[1]['tag_uid'] == '0000000000000000'           # no tag: left as it was
    assert scenario['messages_before_start'][1]['message']['print']['note'] == \
        'a {{brace}} and a dev {serial}'
    # The owner reads, first, what was replaced and what was left as it was.
    replaced = printed.split('replaced:')[1].split('left as it was:')[0]
    for path in ('info.module[].sn', 'print.ams.ams[].tray[].tag_uid',
                 'print.ams.ams[].tray[].tray_uuid', 'print.subtask_name', 'print.note',
                 'print.net.info[].ip', 'print.ipcam.rtsp_url'):
        assert path in replaced
    left = printed.split('left as it was:')[1]
    assert 'print.ams.ams[].tray[].tray_type: "PLA"' in left
    assert 'info.module[].sw_ver: "01.02.00.00"' in left


def test_the_split_is_at_the_connectors_start_sent_report(tmp_path):
    (code, printed, err), out = cut(tmp_path, stretch(tmp_path))
    assert code == 0, err
    scenario = json.loads(read(out))
    before, after = scenario['messages_before_start'], scenario['messages_after_start']
    # In order, each once, only this connector's, only inside the stretch; the message that
    # is not JSON is left out and said so.
    assert [m['after_s'] for m in before] == [0, 1.5]
    assert before[1]['message']['print']['gcode_state'] == 'FINISH'
    assert [m['message']['print']['gcode_state'] for m in after] == ['PREPARE', 'RUNNING']
    assert [m['after_s'] for m in after] == [2.25, 0.75]
    assert after[0]['message']['print']['subtask_name'] == '{subtask}'
    assert after[0]['message']['print']['gcode_file'] == '/data/{file}'
    assert before[1]['message']['print']['subtask_name'] == '{other}'
    assert before[1]['message']['print']['gcode_file'] == '{other}.gcode.3mf'
    assert 'not JSON' in printed and 'seq 4' in printed
    assert NAME not in read(out) and OLD not in read(out)


def test_a_stretch_with_no_start_is_all_messages_before_start(tmp_path):
    (code, _, err), out = cut(tmp_path, stretch(tmp_path, with_start=False))
    assert code == 0, err
    scenario = json.loads(read(out))
    assert scenario['messages_after_start'] == []
    assert [m['message']['print'].get('gcode_state')
            for m in scenario['messages_before_start'][1:]] == ['FINISH', 'PREPARE', 'RUNNING']
    # With no start there is no uploaded file: every print's name is another print's.
    assert scenario['messages_before_start'][2]['message']['print']['subtask_name'] == '{other}'


def test_two_starts_in_the_stretch_stop_it(tmp_path):
    log = stretch(tmp_path)
    write_log(log, '2026/11/28/181500-0a1b2c3e.jsonl', [start_sent('2026-11-28T18:15:00.000Z')])
    (code, _, err), out = cut(tmp_path, log)
    assert code == 2 and 'start_sent' in err and not os.path.exists(out)


def test_the_access_code_anywhere_fails_it_naming_the_field_and_never_the_code(tmp_path):
    log = stretch(tmp_path)
    marked = write_log(log, '2026/11/28/181100-0a1b2c3e.jsonl', [
        entry(8, '2026-11-28T18:11:00.000Z', a_print(net={'pw': '[access code]'}), found=True),
        entry(9, '2026-11-28T18:11:01.000Z', a_print(wifi={'pass': f'x{CODE}y'})),
        entry(10, '2026-11-28T18:11:02.000Z', raw=b'\x00pass=' + CODE.encode())])
    (code, printed, err), out = cut(tmp_path, log)
    assert code == 1 and not os.path.exists(out)
    assert CODE not in printed + err
    assert f'{marked}:2' in printed + err and 'message.print.wifi.pass' in printed + err
    assert f'{marked}:3' in printed + err and 'raw_base64' in printed + err
    # Each message marked access_code_found comes first of all, with its key path.
    assert printed.startswith('1 printer message carries access_code_found')
    assert f'{marked}:1: print.net.pw' in printed
    # In the settings file instead of the environment, the same.
    settings = tmp_path / 'settings'
    settings.mkdir()
    (settings / 'config.toml').write_text(
        f'access_code = "{CODE}"\nprinter_serial = "{SERIAL}"\n', encoding='utf-8')
    out2 = str(tmp_path / 'cut2.json')
    code, printed, err = run(['scenario', log, '--connector', CONNECTOR,
                              '--from', '2026-11-28T18:05:00Z', '--to', '2026-11-28T18:30:00Z',
                              '--out', out2, '--settings', str(settings)])
    assert code == 1 and not os.path.exists(out2) and CODE not in printed + err


def test_an_address_is_replaced(tmp_path):
    (code, _, err), out = cut(tmp_path, stretch(tmp_path))
    assert code == 0, err
    text = read(out)
    assert '192.168.1.40' not in text
    status = json.loads(text)['messages_before_start'][1]['message']['print']
    assert status['ipcam']['rtsp_url'] == 'rtsps://192.0.2.1/streaming/live/1'
    # The H2S is believed to give its own address as a number, low byte first.
    assert status['net']['info'][0]['ip'] == tool.ADDRESS_NUMBER == 0x010200C0
    assert status['net']['info'][0]['mask'] == 16777215


def test_the_scenario_loads_and_plays_in_the_simulator(tmp_path, monkeypatch):
    from simulator import printer
    (code, _, err), out = cut(tmp_path, stretch(tmp_path))
    assert code == 0, err
    folder = tmp_path / 'scenarios'
    folder.mkdir()
    (folder / 'from_the_log.json').write_text(read(out), encoding='utf-8')
    monkeypatch.setattr(printer, 'SCENARIOS', str(folder))
    scenario = printer.load_scenario('from_the_log')
    simulated = printer.SimulatedPrinter(scenario, serial='SIM00H2S0001')   # never started
    # Played by the simulated printer's own player: each message before the start at a
    # step, the start's answer at once, then each message after it at a step.
    before = len(scenario['messages_before_start'])
    while simulated.step():
        pass
    assert len(simulated.published) == before
    simulated.files['part.gcode.3mf'] = b'sliced'
    simulated.received('part.gcode.3mf')
    simulated._start_print({'command': 'project_file', 'file': 'part.gcode.3mf'})
    assert simulated.started == ['part.gcode.3mf']
    while simulated.step():
        pass
    played = simulated.published
    assert len(played) == 4 == before + len(scenario['messages_after_start'])
    assert played[0]['info']['module'][0]['sn'] == 'SIM00H2S0001'
    assert played[1]['print']['note'] == 'a {brace} and a dev SIM00H2S0001'
    assert played[2]['print']['subtask_name'] == 'part'
    assert played[2]['print']['gcode_file'] == '/data/part.gcode.3mf'
    assert simulated.status['gcode_state'] == 'RUNNING'


def test_the_scenario_command_stops_on_what_it_cannot_do(tmp_path):
    log = stretch(tmp_path)
    out = str(tmp_path / 'cut.json')
    base = ['scenario', log, '--connector', CONNECTOR, '--out', out]
    times = ['--from', '2026-11-28T18:05:00Z', '--to', '2026-11-28T18:30:00Z']
    code, _, err = run(base + ['--from', 'soon', '--to', '2026-11-28T18:30:00Z',
                               '--serial', SERIAL], environ=ENV)
    assert code == 2 and 'soon' in err
    code, _, err = run(base + times, environ=ENV)                  # no serial known
    assert code == 2 and 'SERIAL=' in err and 'SETTINGS=' in err
    code, _, err = run(base + times + ['--serial', SERIAL])        # no access code
    assert code == 2 and 'PENGUIN_PRINTER_ACCESS_CODE' in err
    code, _, err = run(base + ['--from', '2026-11-28T20:00:00Z', '--to', '2026-11-28T21:00:00Z',
                               '--serial', SERIAL], environ=ENV)
    assert code == 2 and 'no printer messages' in err and CONNECTOR in err
    assert not os.path.exists(out)
    nowhere = str(tmp_path / 'missing' / 'cut.json')
    code, _, err = run(['scenario', log, '--connector', CONNECTOR, '--out', nowhere,
                        '--serial', SERIAL] + times, environ=ENV)
    assert code == 2 and nowhere in err
    code, _, err = run(['scenario', str(tmp_path / 'no-log'), '--connector', CONNECTOR,
                        '--out', out, '--serial', SERIAL] + times, environ=ENV)
    assert code == 2 and 'no-log' in err
    code, _, err = run(base + times + ['--serial', SERIAL], environ=ENV)
    assert code == 0, err
