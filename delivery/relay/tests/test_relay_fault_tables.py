"""The printers' fault tables as checked in (`make -C delivery fault-tables` writes them),
opened as the installed relay package opens them, through `importlib.resources`."""
import json
import pathlib
import re
import tomllib
from importlib import resources

PYPROJECT = pathlib.Path(__file__).resolve().parents[1] / 'pyproject.toml'


def tag_of_pyproject():
    with open(PYPROJECT, 'rb') as fh:
        return tomllib.load(fh)['tool']['penguin-delivery']['orca-fault-tables']


def tables():
    folder = resources.files('penguin_delivery_relay') / 'fault_tables'
    return {entry.name.removesuffix('.json'): json.loads(entry.read_text(encoding='utf-8'))
            for entry in folder.iterdir() if entry.name.endswith('.json')}


def test_there_are_seven_tables_and_each_names_the_tag_of_pyproject():
    found = tables()
    assert sorted(found) == ['093', '094', '20P', '22E', '239', '26A', '31B']
    assert {table['orca'] for table in found.values()} == {tag_of_pyproject()}
    assert all(sorted(table) == ['health', 'orca', 'print_error'] for table in found.values())


def test_093_holds_05008061_with_the_words_the_h2s_showed():
    assert tables()['093']['print_error']['05008061'] == (
        'No print plate detected. Please make sure it is placed correctly.')


def test_093_words_0300400C_and_0500400E_as_a_cancelling():
    errors = tables()['093']['print_error']
    for code in ('0300400C', '0500400E'):
        assert re.search(r'cancel', errors[code], re.IGNORECASE), (code, errors[code])


def test_every_code_is_8_or_16_capital_hexadecimal_digits():
    for prefix, table in tables().items():
        for code in table['print_error']:
            assert re.fullmatch(r'[0-9A-F]{8}', code), (prefix, code)
        for code in table['health']:
            assert re.fullmatch(r'[0-9A-F]{16}', code), (prefix, code)
        assert all(isinstance(m, str) for m in [*table['print_error'].values(),
                                                *table['health'].values()])
