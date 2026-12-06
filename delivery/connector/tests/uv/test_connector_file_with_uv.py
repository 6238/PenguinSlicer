"""`connector.py` with the real `uv`: fetched, changed, and with the server not answering
(`make -C delivery test-uv`, marker `uv`; beside the fast suite as the simulated printer's
tests are, since each starts real processes over loopback sockets; eight tests in about four
seconds on an aarch64 Linux machine).

What a fake of `uv` cannot show, and so why these run the real one: how the installed `uv`
reads the file's metadata block, fetches a wheel named by its address again at each start,
keeps the script's environment between starts, and what it does when the server or a package
is out of reach. `connector.py`'s own logic around `uv` is held with a fake `uv` in the fast
suite (test_connector_file.py).

A toy (tests/uv/toy/) stands for the connector's package: the same name and version, packed
by the relay's own `pack_connector` with the real template, one dependency, `toydep==1.0`, a
second toy package. A loopback server on a port the system picks serves the filled template
and the toy's wheel, as the front server serves them. A folder of the test's holds `toydep`'s
wheel and is `uv`'s only place to find packages, standing for the public package index.
`UV_CACHE_DIR` is in the test's folder, `UV_PYTHON` the test's own interpreter and
`UV_PYTHON_DOWNLOADS=never`, so nothing but loopback is reached.

This is the only check of how the installed `uv` keeps a script's environment: a later `uv`
may keep it otherwise, and this target, run with whatever `uv` is installed, says so.
"""
import base64
import hashlib
import http.server
import io
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import threading
import urllib.request
import zipfile

import pytest

from penguin_delivery_relay import ADDRESS_PLACEHOLDER, WHEEL_NAME, pack_connector

pytestmark = [pytest.mark.uv]

HERE = pathlib.Path(__file__).resolve().parent
CONNECTOR = HERE.parents[1]
TOY = HERE / 'toy'
UV = shutil.which('uv')
FALLBACK = ("Could not fetch the printer connector's latest code; "
            "running the copy on this computer.")
#: The longest one `uv` command may take: a bound against a hang, never a wait. A command
#: takes about a quarter of a second; the suite's limit for one test (30 s, pyproject.toml)
#: ends a test of several.
UV_BOUND_S = 20


def wheel(name, version, modules, requires=()):
    """A wheel of `modules` ({path in the wheel: text}), written with zipfile."""
    dist_info = f'{name}-{version}.dist-info'
    files = {path: text.encode('utf-8') for path, text in modules.items()}
    files[f'{dist_info}/METADATA'] = ''.join(
        [f'Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n']
        + [f'Requires-Dist: {r}\n' for r in requires]).encode('utf-8')
    files[f'{dist_info}/WHEEL'] = (b'Wheel-Version: 1.0\nGenerator: test\n'
                                   b'Root-Is-Purelib: true\nTag: py3-none-any\n')
    record = ''
    for path, data in files.items():
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=')
        record += f'{path},sha256={digest.decode()},{len(data)}\n'
    files[f'{dist_info}/RECORD'] = (record + f'{dist_info}/RECORD,,\n').encode('utf-8')
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as zf:
        for path, data in files.items():
            zf.writestr(path, data)
    return out.getvalue()


class Served:
    """The front server's two routes, from bytes the test can change."""

    def __init__(self):
        self.files = {}
        self.asked = []
        served = self

        class Handler(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                self._answer(body=True)

            def do_HEAD(self):
                self._answer(body=False)

            def _answer(self, body):
                served.asked.append(self.path)
                data = served.files.get(self.path)
                if data is None:
                    self.send_response(404)
                    self.send_header('Content-Length', '0')
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                if body:
                    self.wfile.write(data)

            def log_message(self, *args):
                pass

        self.server = http.server.HTTPServer(('127.0.0.1', 0), Handler)
        self.address = f'http://127.0.0.1:{self.server.server_address[1]}'
        # The poll interval is how long `shutdown` waits for the serving loop to see it; the
        # default half second would be a real wait at every test's end.
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       kwargs={'poll_interval': 0.01}, daemon=True)
        self.thread.start()
        self.running = True

    def stop(self):
        if self.running:
            self.running = False
            self.server.shutdown()
            self.server.server_close()
            self.thread.join(timeout=10)


class Setup:
    """A toy deploy, its server, the folder standing for the package index, and the folder
    a person downloaded `connector.py` into."""

    def __init__(self, root, folder_name='Shop Downloads'):
        self.root = root
        self.toy = root / 'toy'
        shutil.copytree(TOY, self.toy, ignore=shutil.ignore_patterns('__pycache__'))
        shutil.copy(CONNECTOR / 'connector.py', self.toy / 'connector.py')
        self.index = root / 'index'
        self.index.mkdir()
        for name in ('toydep', 'toyextra'):
            (self.index / f'{name}-1.0-py3-none-any.whl').write_bytes(
                wheel(name, '1.0', {f'{name}.py': f'NAME = "{name}"\n'}))
        self.served = Served()
        self.deploy()
        self.folder = root / folder_name
        self.folder.mkdir(parents=True)
        with urllib.request.urlopen(f'{self.served.address}/connector.py', timeout=10) as r:
            self.script = self.folder / 'connector.py'
            self.script.write_bytes(r.read())
        self.env = {k: v for k, v in os.environ.items()
                    if not k.startswith('UV_') and k not in ('UV', 'VIRTUAL_ENV')}
        self.env.update(UV_CACHE_DIR=str(root / 'cache'), UV_PYTHON=sys.executable,
                        UV_PYTHON_DOWNLOADS='never', UV_NO_INDEX='1',
                        UV_FIND_LINKS=str(self.index))

    def deploy(self, mark='first', extra=()):
        """Pack the toy as the front server packs the connector at its start, and serve it."""
        package = self.toy / 'penguin_delivery_connector'
        (package / '__init__.py').write_text(f'MARK = {mark!r}\nEXTRA = {tuple(extra)!r}\n')
        pins = ['toydep==1.0', *(f'{name}==1.0' for name in extra)]
        (self.toy / 'pyproject.toml').write_text(
            '[project]\nname = "penguin-delivery-connector"\nversion = "1.1.0"\n'
            'requires-python = ">=3.11"\n'
            f'dependencies = {json.dumps(pins)}\n')
        files = pack_connector(self.toy)
        self.served.files = {
            '/connector.py': files.script_template.replace(
                ADDRESS_PLACEHOLDER, self.served.address).encode('utf-8'),
            f'/connector/{files.wheel_name}': files.wheel}
        return files

    def start(self, *argv, command=None):
        """`uv run connector.py <argv>`, as on Windows; what it printed, parsed."""
        command = command or [UV, 'run', self.script.name]
        done = subprocess.run([*command, *argv], cwd=self.folder, env=self.env,
                              stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=UV_BOUND_S)
        lines = [line for line in done.stdout.splitlines() if line.startswith('{')]
        return done, (json.loads(lines[-1]) if lines else None)


@pytest.fixture
def setup(tmp_path):
    made = Setup(tmp_path)
    yield made
    made.served.stop()


def started(done, said):
    assert done.returncode == 0, done.stderr
    assert said is not None, done.stdout + done.stderr
    return said


def test_the_file_fetched_and_run_prints_the_first_mark(setup):
    said = started(*setup.start('pair', '--fresh'))
    assert said['mark'] == 'first'
    assert said['dependencies'] == ['toydep']
    assert said['fetched'] is True and said['fetch_error'] is None
    assert said['address'] == setup.served.address
    assert said['script'] == str(setup.script)
    assert said['home'] == str(setup.folder / 'printer-connector')
    assert said['argv'] == ['pair', '--fresh']
    assert f'/connector/{WHEEL_NAME}' in setup.served.asked


def test_started_again_with_the_code_changed_it_runs_the_new_code_under_the_same_name(setup):
    """The wheel's placeholder version never changes, so its file name and metadata are the
    same across deploys; only the code, and so the code id, differs. `uv` still installs
    the new wheel at the next start."""
    first = setup.deploy(mark='first')
    said = started(*setup.start('run'))
    assert (said['mark'], said['code_of']) == ('first', first.code_of)
    second = setup.deploy(mark='second')
    assert second.wheel_name == first.wheel_name == WHEEL_NAME
    assert second.code_of != first.code_of
    done, said = setup.start('run')
    said = started(done, said)
    assert (said['mark'], said['code_of']) == ('second', second.code_of)
    assert said['fetched'] is True
    assert FALLBACK not in done.stderr


def test_started_with_the_server_stopped_it_says_the_fallback_line_and_prints_the_last_mark(
        setup):
    assert started(*setup.start('run'))['mark'] == 'first'
    setup.served.stop()
    done, said = setup.start('run')
    said = started(done, said)
    assert said['mark'] == 'first'
    assert said['fetched'] is False and said['fetch_error']
    assert re.search(r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ' + re.escape(FALLBACK) + '$',
                     done.stderr, re.MULTILINE), done.stderr


def test_started_with_the_server_answering_and_the_packages_folder_gone_it_says_the_fallback_line_and_the_entry_is_given_the_reason(  # noqa: E501
        setup):
    assert started(*setup.start('run'))['mark'] == 'first'
    shutil.rmtree(setup.index)
    setup.deploy(mark='second')
    done, said = setup.start('run')
    said = started(done, said)
    assert FALLBACK in done.stderr
    assert said['mark'] == 'first'
    assert said['fetched'] is False and said['fetch_error']


def test_a_new_wheel_that_adds_a_dependency_is_picked_up(setup):
    assert started(*setup.start('run'))['dependencies'] == ['toydep']
    setup.deploy(mark='second', extra=['toyextra'])
    said = started(*setup.start('run'))
    assert said['mark'] == 'second'
    assert said['dependencies'] == ['toydep', 'toyextra']


def test_a_file_that_asks_for_a_later_uv_than_the_one_installed_stops_with_uvs_own_sentence(
        setup):
    text = setup.script.read_text(encoding='utf-8')
    assert 'required-version = ">=0.8.14"' in text
    setup.script.write_text(text.replace('required-version = ">=0.8.14"',
                                         'required-version = ">=99"'), encoding='utf-8')
    done, said = setup.start('run')
    assert done.returncode != 0
    assert said is None
    assert '>=99' in done.stderr and 'uv' in done.stderr
    assert FALLBACK not in done.stderr


@pytest.mark.skipif(sys.platform.startswith('win'), reason='no execute bit on Windows')
def test_uv_run_connector_py_and_dot_slash_connector_py_both_work(setup):
    assert started(*setup.start('run'))['mark'] == 'first'
    mode = setup.script.stat().st_mode
    setup.script.chmod(mode | stat.S_IXUSR)
    setup.env['PATH'] = os.pathsep.join([os.path.dirname(UV), setup.env.get('PATH', '')])
    done, said = setup.start('status', command=['./connector.py'])
    said = started(done, said)
    assert said['mark'] == 'first' and said['argv'] == ['status']
    assert done.stderr == ''


def test_a_folder_with_a_space_and_another_projects_pyproject_changes_nothing(tmp_path):
    made = Setup(tmp_path, folder_name='Robot Code/Shop Downloads')
    try:
        project = made.folder / 'pyproject.toml'
        project.write_text('[project]\nname = "robot-code"\nversion = "0.1.0"\n'
                           'dependencies = ["toyextra==1.0"]\n')
        before = sorted(p.name for p in made.folder.iterdir())
        said = started(*made.start('run'))
        assert said['mark'] == 'first' and said['dependencies'] == ['toydep']
        assert said['home'] == str(made.folder / 'printer-connector')
        assert sorted(p.name for p in made.folder.iterdir()) == before
        assert project.read_text().startswith('[project]\nname = "robot-code"')
    finally:
        made.served.stop()
