"""The connector's code packed as one wheel (connector_files.py): what the front server hands
out as `/connector/<WHEEL_NAME>`, and `connector.py`'s text before the address is written in.

Each test packs a folder of its own, made from the connector's real package and pyproject.toml
and a template of the test's, so that a change of the connector's code is packed as it is."""
import base64
import csv
import hashlib
import io
import pathlib
import re
import shutil
import tomllib
import zipfile

import pytest

from penguin_delivery_relay import (ADDRESS_PLACEHOLDER, WHEEL_NAME, ConnectorFiles,
                                    ConnectorUnusable, pack_connector)

CONNECTOR = pathlib.Path(__file__).resolve().parents[2] / 'connector'
TEMPLATE = ('#!/usr/bin/env -S uv run --quiet --script\n'
            f'# penguin-delivery-connector @ {ADDRESS_PLACEHOLDER}/connector/{WHEEL_NAME}\n'
            'print("the template")\n')
DIST_INFO = 'penguin_delivery_connector-1.1.0.dist-info'


@pytest.fixture
def folder(tmp_path):
    """A connector folder: the real package, without its caches, the real pyproject.toml, its
    tests (which the wheel must leave out) and a template."""
    made = tmp_path / 'connector'
    shutil.copytree(CONNECTOR / 'penguin_delivery_connector', made / 'penguin_delivery_connector',
                    ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copy(CONNECTOR / 'pyproject.toml', made / 'pyproject.toml')
    (made / 'tests').mkdir()
    (made / 'tests' / 'test_something.py').write_text('def test(): pass\n')
    (made / 'connector.py').write_text(TEMPLATE)
    cache = made / 'penguin_delivery_connector' / '__pycache__'
    cache.mkdir()
    (cache / 'config.cpython-311.pyc').write_bytes(b'\x00compiled')
    return made


def opened(files):
    return zipfile.ZipFile(io.BytesIO(files.wheel))


def test_the_names_are_fixed():
    assert WHEEL_NAME == 'penguin_delivery_connector-1.1.0-py3-none-any.whl'
    assert ADDRESS_PLACEHOLDER == '__PENGUINSLICER_ADDRESS__'


def test_two_packings_of_one_folder_are_the_same_bytes(folder):
    first, second = pack_connector(folder), pack_connector(folder)
    assert isinstance(first, ConnectorFiles)
    assert first == second
    assert first.wheel_name == WHEEL_NAME
    assert first.script_template == TEMPLATE
    # Every entry carries one fixed time, so a file's time on the disk changes nothing.
    assert {info.date_time for info in opened(first).infolist()} == {(1980, 1, 1, 0, 0, 0)}
    (folder / 'penguin_delivery_connector' / 'paths.py').touch()
    assert pack_connector(folder).wheel == first.wheel


def test_the_codes_mark_is_the_same_for_the_same_files_and_changes_with_one_byte(folder,
                                                                               tmp_path):
    first = pack_connector(folder)
    assert re.fullmatch(r'[0-9a-f]{12}', first.code_of)
    elsewhere = tmp_path / 'elsewhere'
    shutil.copytree(folder, elsewhere)
    assert pack_connector(elsewhere).code_of == first.code_of
    # Only the package's files make the mark: the template and the tests do not.
    (folder / 'tests' / 'test_something.py').write_text('def test(): assert True\n')
    assert pack_connector(folder).code_of == first.code_of
    module = folder / 'penguin_delivery_connector' / 'abilities.py'
    module.write_bytes(module.read_bytes() + b' ')
    changed = pack_connector(folder)
    assert changed.code_of != first.code_of
    assert changed.wheel != first.wheel
    # A file renamed, its bytes unchanged, is another package too.
    module.write_bytes(module.read_bytes()[:-1])
    assert pack_connector(folder).code_of == first.code_of
    module.rename(module.with_name('abilities_renamed.py'))
    assert pack_connector(folder).code_of != first.code_of


def test_the_wheel_holds_every_module_and_no_test_and_no_cache(folder):
    files = pack_connector(folder)
    names = opened(files).namelist()
    modules = sorted(f'penguin_delivery_connector/{path.name}'
                     for path in (folder / 'penguin_delivery_connector').glob('*.py'))
    code = 'penguin_delivery_connector/_code_of.py'
    assert names == sorted(modules + [code]) + [f'{DIST_INFO}/{name}'
                                                for name in ('METADATA', 'WHEEL', 'RECORD')]
    assert not any('test' in name.split('/')[0] or '__pycache__' in name
                   or name.endswith('.pyc') or name == 'connector.py' for name in names)
    for module in modules:
        assert opened(files).read(module) == (folder / module).read_bytes()
    assert opened(files).read(code).decode() == f'CODE_OF = "{files.code_of}"\n'
    assert not (folder / 'penguin_delivery_connector' / '_code_of.py').exists()


def test_a_code_of_module_left_in_the_folder_is_replaced_by_the_packings(folder):
    clean = pack_connector(folder)
    (folder / 'penguin_delivery_connector' / '_code_of.py').write_text('CODE_OF = "stale"\n')
    assert pack_connector(folder) == clean


def test_record_names_every_file_with_its_true_hash(folder):
    wheel = opened(pack_connector(folder))
    rows = list(csv.reader(io.StringIO(wheel.read(f'{DIST_INFO}/RECORD').decode())))
    assert [row[0] for row in rows] == wheel.namelist()
    for name, digest, size in rows:
        if name == f'{DIST_INFO}/RECORD':
            assert (digest, size) == ('', '')
            continue
        data = wheel.read(name)
        expected = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=')
        assert digest == f'sha256={expected.decode()}'
        assert size == str(len(data))


def test_the_wheel_file_names_its_tag_and_purelib(folder):
    text = opened(pack_connector(folder)).read(f'{DIST_INFO}/WHEEL').decode()
    assert text.splitlines() == ['Wheel-Version: 1.0', 'Generator: penguinslicer',
                                 'Root-Is-Purelib: true', 'Tag: py3-none-any']


def test_metadata_names_the_five_pins_exactly_as_pyproject_does(folder):
    with open(folder / 'pyproject.toml', 'rb') as handle:
        project = tomllib.load(handle)['project']
    lines = opened(pack_connector(folder)).read(f'{DIST_INFO}/METADATA').decode().splitlines()
    assert lines[:4] == ['Metadata-Version: 2.1', 'Name: penguin-delivery-connector',
                         'Version: 1.1.0', f'Requires-Python: {project["requires-python"]}']
    pins = [line.removeprefix('Requires-Dist: ') for line in lines
            if line.startswith('Requires-Dist: ')]
    assert pins == project['dependencies']
    assert len(pins) == 5


def test_a_folder_without_the_package_or_without_the_template_or_whose_template_lacks_the_placeholder_is_unusable(  # noqa: E501
        folder, tmp_path):
    def refused(path, words):
        with pytest.raises(ConnectorUnusable) as caught:
            pack_connector(path)
        assert words in str(caught.value)
        assert str(path) in str(caught.value)

    refused(tmp_path / 'nowhere', 'penguin_delivery_connector')
    shutil.copytree(folder, tmp_path / 'no-template')
    (tmp_path / 'no-template' / 'connector.py').unlink()
    refused(tmp_path / 'no-template', 'connector.py')
    shutil.copytree(folder, tmp_path / 'no-placeholder')
    (tmp_path / 'no-placeholder' / 'connector.py').write_text('print("no address")\n')
    refused(tmp_path / 'no-placeholder', ADDRESS_PLACEHOLDER)
    shutil.copytree(folder, tmp_path / 'no-package')
    shutil.rmtree(tmp_path / 'no-package' / 'penguin_delivery_connector')
    refused(tmp_path / 'no-package', 'penguin_delivery_connector')
    shutil.copytree(folder, tmp_path / 'no-project')
    (tmp_path / 'no-project' / 'pyproject.toml').unlink()
    refused(tmp_path / 'no-project', 'pyproject.toml')
    shutil.copytree(folder, tmp_path / 'other-version')
    project = tmp_path / 'other-version' / 'pyproject.toml'
    project.write_text(project.read_text().replace('version = "1.1.0"', 'version = "1.2.0"'))
    refused(tmp_path / 'other-version', '1.1.0')
    shutil.copytree(folder, tmp_path / 'not-text')
    (tmp_path / 'not-text' / 'connector.py').write_bytes(b'\xff\xfe' + TEMPLATE.encode())
    refused(tmp_path / 'not-text', 'connector.py')
