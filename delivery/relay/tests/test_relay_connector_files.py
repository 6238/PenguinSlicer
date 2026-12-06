"""The connector's code packed as one wheel (connector_files.py): what the front server hands
out as `/connector/<WHEEL_NAME>`, and `connector.py`'s text before the address is written in.

Each test packs a folder of its own, made from the connector's real package and pyproject.toml
and a template of the test's, so that a change of the connector's code is packed as it is."""
import base64
import csv
import hashlib
import io
import os
import pathlib
import re
import shutil
import subprocess
import time
import tomllib
import zipfile

import pytest

from penguin_delivery_relay import (ADDRESS_PLACEHOLDER, WHEEL_NAME, ConnectorFiles,
                                    ConnectorUnusable, pack_connector)
from penguin_delivery_relay.connector_files import build_time_of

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
    # The test's folder is in no repository: no build time.
    assert files.build_time is None
    assert opened(files).read(code).decode() == (f'CODE_OF = "{files.code_of}"\n'
                                                 'BUILD_TIME = None\n')
    assert not (folder / 'penguin_delivery_connector' / '_code_of.py').exists()


# -- the build time ---------------------------------------------------------------------------

def git(folder, *args, when='2026-12-05T22:03:11Z', authored='2026-11-01T08:00:00Z'):
    """Run git in `folder`, a commit made at `when` of a change authored at `authored`
    (as a rebased or merged commit is), with no setting of this machine's."""
    environment = {'GIT_CONFIG_GLOBAL': '/dev/null', 'GIT_CONFIG_NOSYSTEM': '1',
                   'GIT_AUTHOR_DATE': authored, 'GIT_COMMITTER_DATE': when,
                   'HOME': str(folder),
                   'PATH': os.environ.get('PATH', '')}
    subprocess.run(['git', '-c', 'user.name=t', '-c', 'user.email=t@t', '-c',
                    'commit.gpgsign=false', *args], cwd=folder, env=environment, check=True,
                   capture_output=True)


@pytest.fixture
def committed(folder):
    """The connector's folder, committed whole at 2026-12-05T22:03:11Z."""
    git(folder, 'init', '-q')
    git(folder, 'add', '-A')
    git(folder, 'commit', '-q', '-m', 'the connector')
    return folder


def test_the_build_time_is_the_last_commit_of_the_packed_files_in_utc(committed):
    files = pack_connector(committed)
    assert files.build_time == '2026-12-05T22:03:11Z'
    assert f'BUILD_TIME = "2026-12-05T22:03:11Z"\n' in opened(files).read(
        'penguin_delivery_connector/_code_of.py').decode()
    # Two packings of the same commit are the same bytes, the build time with them.
    assert pack_connector(committed) == files


def test_a_commit_that_changes_nothing_packed_leaves_the_build_time(committed):
    (committed / 'notes.txt').write_text('not packed\n')
    (committed / 'connector.py').write_text(TEMPLATE + '# changed\n')
    git(committed, 'add', '-A')
    git(committed, 'commit', '-q', '-m', 'other files', when='2026-12-06T09:00:00Z')
    assert pack_connector(committed).build_time == '2026-12-05T22:03:11Z'


def test_a_changed_packed_file_has_no_build_time_until_it_is_committed(committed):
    module = committed / 'penguin_delivery_connector' / 'entry.py'
    module.write_text(module.read_text() + '\n# changed\n')
    assert pack_connector(committed).build_time is None
    git(committed, 'commit', '-q', '-am', 'the change', when='2026-12-06T09:00:00Z')
    assert pack_connector(committed).build_time == '2026-12-06T09:00:00Z'


def test_a_new_module_not_yet_committed_has_no_build_time(committed):
    (committed / 'penguin_delivery_connector' / 'added.py').write_text('X = 1\n')
    assert pack_connector(committed).build_time is None


def test_a_module_an_ignore_rule_hides_is_packed_and_so_has_no_build_time(committed):
    (committed / '.gitignore').write_text('hidden.py\n')
    git(committed, 'add', '.gitignore')
    git(committed, 'commit', '-q', '-m', 'ignore', when='2026-12-06T09:00:00Z')
    (committed / 'penguin_delivery_connector' / 'hidden.py').write_text('X = 1\n')
    assert pack_connector(committed).build_time is None


def test_the_build_time_is_utc_whatever_the_machines_zone(committed, monkeypatch):
    monkeypatch.setenv('TZ', 'America/Los_Angeles')
    time.tzset()
    try:
        assert pack_connector(committed).build_time == '2026-12-05T22:03:11Z'
    finally:
        monkeypatch.undo()
        time.tzset()


class Git:
    """A stand-in for `subprocess.run`, answering each git command as given."""

    def __init__(self, shallow='false\n', changed='', stamp='1796508191\n', fails=None):
        self.answers = {'rev-parse': shallow, 'status': changed, 'log': stamp}
        self.fails = fails

    def __call__(self, command, **kwargs):
        if self.fails is not None:
            raise self.fails
        out = self.answers[command[3]]
        return subprocess.CompletedProcess(command, 0 if out is not None else 128,
                                           stdout=out or '', stderr='')


@pytest.mark.parametrize('run', [
    Git(fails=FileNotFoundError('git')), Git(fails=subprocess.TimeoutExpired('git', 10)),
    Git(shallow='true\n'), Git(shallow=None), Git(changed=' M x.py\n'), Git(changed=None),
    Git(stamp=''), Git(stamp=None), Git(stamp='soon\n'), Git(stamp='١٢٣\n'),
    Git(stamp='-5\n')], ids=lambda run: repr(run.answers) + repr(run.fails))
def test_no_git_a_shallow_history_or_an_answer_not_understood_gives_no_build_time(folder, run):
    assert pack_connector(folder, run=run).build_time is None


def test_the_build_time_is_the_commit_time_in_utc(folder):
    assert build_time_of(folder, run=Git(stamp='1796508191\n')) == '2026-12-05T22:03:11Z'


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
