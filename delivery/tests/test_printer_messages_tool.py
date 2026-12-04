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
          raw=None, found=False):
    fields = {'time': at, 'component': 'connector', 'event': 'printer_message',
              'connector': connector, 'group': '61a9c0d2e4b7f80012345678', 'boot': boot,
              'seq': seq, 'connector_time': at}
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
