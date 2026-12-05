"""The command that takes the printers' fault tables from Orca's repository
(`make fault-tables`), on a small listing and small files in Orca's shape that a fake fetch
serves: no network."""
import importlib.util
import json
import os

import pytest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts',
                      'take_fault_tables.py')
spec = importlib.util.spec_from_file_location('take_fault_tables', SCRIPT)
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)

TAG = 'v9.9.9'


def orca_file(hms, errors):
    """A file in the shape of Orca's `resources/hms/hms_<language>_<prefix>.json`, with
    fields the command must not keep: Orca's own versions, and an entry's other keys."""
    data = {
        'device_hms': {'ver': 1, 'en': [{'ecode': c, 'intro': m, 'image': 'picture.png'}
                                        for c, m in hms]},
        'device_error': {'ver': 2, 'en': [{'ecode': c, 'intro': m} for c, m in errors]},
    }
    return json.dumps({'result': 0, 't': 1, 'ver': 3, 'data': data}).encode('utf-8')


def listing(*names):
    return json.dumps([{'name': n, 'type': 'file'} for n in names]
                      + [{'name': 'local_image', 'type': 'dir'}]).encode('utf-8')


class FakeOrca:
    """Serves the listing and the files at the URLs the command asks for, and records them."""

    def __init__(self, files):
        self.files = files
        self.asked = []

    def __call__(self, url):
        self.asked.append(url)
        if url == tool.listing_url(TAG):
            return listing(*self.files)
        for name, body in self.files.items():
            if url == tool.file_url(TAG, name):
                return body
        raise AssertionError(f'fetched an address the test does not serve: {url}')


def two_models():
    return FakeOrca({
        'hms_en_093.json': orca_file(
            [('0500020000010001', 'A health message.'), ('0300400000020002', '')],
            [('05008061', 'No print plate detected.'), ('0300400c', 'The task was canceled.')]),
        'hms_de_093.json': orca_file([('0500020000010001', 'Eine Meldung.')], []),
        'hms_action_093.json': b'{"not": "a table"}',
        'hms_en_31B.json': orca_file([], [('0500400E', 'Printing was cancelled.')]),
    })


def test_the_output_holds_only_the_tag_and_codes_with_their_messages():
    tables = tool.take(TAG, two_models())
    assert sorted(tables) == ['093', '31B']
    table = json.loads(tables['093'])
    assert table == {
        'orca': TAG,
        'print_error': {'0300400C': 'The task was canceled.',
                        '05008061': 'No print plate detected.'},
        'health': {'0300400000020002': '', '0500020000010001': 'A health message.'},
    }


def test_another_languages_file_and_the_action_file_are_not_fetched():
    orca = two_models()
    tool.take(TAG, orca)
    assert tool.file_url(TAG, 'hms_de_093.json') not in orca.asked
    assert tool.file_url(TAG, 'hms_action_093.json') not in orca.asked
    assert orca.asked == [tool.listing_url(TAG), tool.file_url(TAG, 'hms_en_093.json'),
                          tool.file_url(TAG, 'hms_en_31B.json')]


def test_a_code_in_lower_case_is_written_in_capitals():
    table = json.loads(tool.take(TAG, two_models())['093'])
    assert '0300400C' in table['print_error'] and '0300400c' not in table['print_error']


def test_an_empty_message_is_kept_as_empty():
    table = json.loads(tool.take(TAG, two_models())['093'])
    assert table['health']['0300400000020002'] == ''


def test_two_runs_give_the_same_bytes_and_the_keys_are_sorted(tmp_path):
    first = tool.take(TAG, two_models())
    tool.write(first, tmp_path)
    once = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    tool.write(tool.take(TAG, two_models()), tmp_path)
    twice = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert once == twice and sorted(once) == ['093.json', '31B.json']
    text = once['093.json'].decode('utf-8')
    assert text.index('"health"') < text.index('"orca"') < text.index('"print_error"')
    assert text.index('"0300400C"') < text.index('"05008061"')


def test_a_table_no_longer_listed_is_removed_and_other_files_are_left(tmp_path):
    (tmp_path / '0AA.json').write_text('{}', encoding='utf-8')
    (tmp_path / '__init__.py').write_text('', encoding='utf-8')
    tool.write(tool.take(TAG, two_models()), tmp_path)
    assert sorted(p.name for p in tmp_path.iterdir()) == ['093.json', '31B.json', '__init__.py']


def test_a_file_that_does_not_parse_stops_the_command_naming_it(tmp_path):
    orca = two_models()
    orca.files['hms_en_31B.json'] = b'{"data": '
    (tmp_path / '093.json').write_text('{"kept": true}', encoding='utf-8')
    with pytest.raises(tool.TakeError, match='hms_en_31B.json'):
        tool.take(TAG, orca)


@pytest.mark.parametrize('body', [
    b'[]',
    json.dumps({'data': {'device_hms': {'en': [{'ecode': '0500', 'intro': 'x'}]},
                         'device_error': {'en': []}}}).encode(),
    json.dumps({'data': {'device_hms': {'en': []},
                         'device_error': {'en': [{'ecode': '0500806G', 'intro': 'x'}]}}}).encode(),
    json.dumps({'data': {'device_hms': {'en': []},
                         'device_error': {'en': [{'ecode': '05008061', 'intro': 7}]}}}).encode(),
    json.dumps({'data': {'device_error': {'en': []}}}).encode(),
])
def test_a_file_not_in_orcas_shape_stops_the_command_naming_it(body):
    orca = two_models()
    orca.files['hms_en_31B.json'] = body
    with pytest.raises(tool.TakeError, match='hms_en_31B.json'):
        tool.take(TAG, orca)


def test_a_listing_with_no_english_table_stops_the_command():
    orca = FakeOrca({'hms_de_093.json': orca_file([], [])})
    with pytest.raises(tool.TakeError, match='no English table'):
        tool.take(TAG, orca)


def test_the_tag_is_read_from_the_relays_pyproject(tmp_path):
    pyproject = tmp_path / 'pyproject.toml'
    pyproject.write_text('[project]\nname = "x"\n\n[tool.penguin-delivery]\n'
                         f'orca-fault-tables = "{TAG}"\n', encoding='utf-8')
    assert tool.read_tag(pyproject) == TAG


def test_a_pyproject_without_the_tag_stops_the_command(tmp_path):
    pyproject = tmp_path / 'pyproject.toml'
    pyproject.write_text('[project]\nname = "x"\n', encoding='utf-8')
    with pytest.raises(tool.TakeError, match='orca-fault-tables'):
        tool.read_tag(pyproject)


def test_the_real_pyproject_names_a_tag():
    assert tool.read_tag(tool.PYPROJECT).startswith('v')


def test_main_writes_the_tables_and_a_failure_exits_1_naming_it(tmp_path, capsys):
    pyproject = tmp_path / 'pyproject.toml'
    pyproject.write_text(f'[tool.penguin-delivery]\norca-fault-tables = "{TAG}"\n',
                         encoding='utf-8')
    out = tmp_path / 'tables'
    assert tool.main(pyproject=pyproject, out=out, fetch=two_models()) == 0
    assert sorted(p.name for p in out.iterdir()) == ['093.json', '31B.json']
    assert '2 tables' in capsys.readouterr().out

    broken = two_models()
    broken.files['hms_en_093.json'] = b'not json'
    assert tool.main(pyproject=pyproject, out=out, fetch=broken) == 1
    assert 'hms_en_093.json' in capsys.readouterr().err
    # Nothing was written: the tables of the run before stand.
    assert json.loads((out / '31B.json').read_text(encoding='utf-8'))['orca'] == TAG


def test_a_fetch_that_fails_stops_the_command_naming_the_address():
    def fetch(url):
        raise OSError('connection refused')

    with pytest.raises(tool.TakeError, match='api.github.com.*connection refused'):
        tool.take(TAG, fetch)


def test_a_listing_that_is_not_a_list_of_files_stops_the_command():
    with pytest.raises(tool.TakeError, match='listing'):
        tool.take(TAG, lambda url: b'{"message": "Not Found"}')
