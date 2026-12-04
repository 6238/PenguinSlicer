"""`connector.py`, the file a person downloads (the template in delivery/connector/).

The template is filled with an address as the front server fills it, written into a folder
of the test's, and loaded as a module; its one function, `main`, is called with the child
process, the clock, the import and the screen injected. No `uv` is run here (that is
tests/uv/, `make -C delivery test-uv`)."""
import ast
import importlib.util
import io
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest import mock

from penguin_delivery_relay import ADDRESS_PLACEHOLDER, WHEEL_NAME

CONNECTOR = pathlib.Path(__file__).resolve().parents[1]
TEMPLATE = CONNECTOR / 'connector.py'
CHECK_NO_OLD_NAME = CONNECTOR.parents[1] / 'contracts' / 'scripts' / 'check_no_old_name.py'
ADDRESS = 'https://print.penguinslicer.example:8443'
#: PEP 723's own regular expression for a metadata block.
PEP_723 = (r'(?m)^# /// (?P<type>[a-zA-Z0-9-]+)$\s(?P<content>(^#(| .*)$\s)+)^# ///$')
DATED = r'\d{4}-\d\d-\d\d \d\d:\d\d:\d\d '
FALLBACK = ("Could not fetch the printer connector's latest code; "
            "running the copy on this computer.")
#: A fixed moment for the dated line: the fast suite reads no real clock.
MOMENT = 1_789_300_000.0


def filled(address=ADDRESS):
    """The template's text with the address written in, as the front server writes it: the
    placeholder stands inside double quotes, and an address of the strict form is the same
    text quoted or not."""
    return TEMPLATE.read_text(encoding='utf-8').replace(ADDRESS_PLACEHOLDER, address)


def metadata(text):
    blocks = [m for m in re.finditer(PEP_723, text) if m.group('type') == 'script']
    assert len(blocks) == 1, blocks
    content = ''.join(line[2:] if line.startswith('# ') else line[1:]
                      for line in blocks[0].group('content').splitlines(keepends=True))
    return tomllib.loads(content)


class Done:
    """What subprocess.run gives back."""

    def __init__(self, returncode, stdout=b'', stderr=b''):
        self.returncode, self.stdout, self.stderr = returncode, stdout, stderr


class FakeEntry:
    def __init__(self, status=0):
        self.status = status
        self.calls = []

    def run(self, **given):
        self.calls.append(given)
        return self.status


class ConnectorFileTestCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.folder = os.path.join(self.dir, 'Downloads é')
        os.mkdir(self.folder)
        self.script = os.path.join(self.folder, 'connector (1).py')
        with open(self.script, 'w', encoding='utf-8') as fh:
            fh.write(filled())
        spec = importlib.util.spec_from_file_location(
            f'connector_file_{id(self)}', self.script)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.children = []
        self.answer = Done(0)
        self.entry = FakeEntry()
        self.imported = []
        self.out = io.StringIO()

    def run_child(self, command, **kwargs):
        self.children.append((command, kwargs))
        if isinstance(self.answer, BaseException):
            raise self.answer
        return self.answer

    def importer(self, name):
        self.imported.append(name)
        if isinstance(self.entry, BaseException):
            raise self.entry
        return self.entry

    def main(self, argv=('run',)):
        with mock.patch.object(sys, 'argv', [self.script, *argv]):
            return self.module.main(run_child=self.run_child, importer=self.importer,
                                    wall=lambda: MOMENT, out=self.out)


class TestTheFetch(ConnectorFileTestCase):
    def test_a_fetch_that_succeeds_calls_the_entry_with_fetched_true_and_says_nothing(self):
        self.assertEqual(self.main(['pair', '--fresh']), 0)
        self.assertEqual(self.out.getvalue(), '')
        self.assertEqual(self.imported, ['penguin_delivery_connector.entry'])
        self.assertEqual(self.entry.calls, [{
            'address': ADDRESS, 'script': self.script,
            'home': os.path.join(self.folder, 'printer-connector'),
            'fetched': True, 'fetch_error': None, 'argv': ['pair', '--fresh']}])

    def test_a_fetch_that_fails_says_one_dated_line_and_calls_the_entry_with_fetched_false_and_the_last_lines_of_the_error(self):  # noqa: E501
        said = '\n'.join(f'line {n}' for n in range(1, 9)) + '\n'
        self.answer = Done(2, stdout=b'', stderr=said.encode('utf-8'))
        self.assertEqual(self.main(), 0)
        self.assertRegex(self.out.getvalue(), f'^{DATED}{re.escape(FALLBACK)}\n$')
        [call] = self.entry.calls
        self.assertIs(call['fetched'], False)
        self.assertEqual(call['fetch_error'], 'line 4\nline 5\nline 6\nline 7\nline 8')

    def test_the_kept_error_is_at_most_two_thousand_characters_and_any_bytes_are_read(self):
        self.answer = Done(1, stderr=b'\xff\xfe ' + b'x' * 5000)
        self.main()
        error = self.entry.calls[0]['fetch_error']
        self.assertEqual(len(error), 2000)
        self.assertTrue(error.endswith('x'))

    def test_a_failure_that_said_nothing_still_gives_a_reason(self):
        self.answer = Done(3)
        self.main()
        self.assertEqual(self.entry.calls[0]['fetch_error'], 'uv sync failed with exit code 3')

    def test_a_missing_uv_says_the_line_and_goes_on_with_the_reason(self):
        self.answer = FileNotFoundError(2, 'No such file or directory')
        self.assertEqual(self.main(), 0)
        self.assertRegex(self.out.getvalue(), f'^{DATED}{re.escape(FALLBACK)}\n$')
        [call] = self.entry.calls
        self.assertIs(call['fetched'], False)
        self.assertIn('No such file or directory', call['fetch_error'])

    def test_the_fallback_line_names_neither_penguinslicer_nor_the_package_index(self):
        line = self.module.FALLBACK
        self.assertEqual(line, FALLBACK)
        for culprit in ('PenguinSlicer', 'index', 'PyPI', 'pypi', 'server', 'network',
                        ADDRESS, 'print.penguinslicer'):
            self.assertNotIn(culprit, line)

    def test_the_fetch_is_asked_with_reinstall_and_the_short_waits(self):
        with mock.patch.dict(os.environ, {'UV': ''}):
            self.main()
        [(command, kwargs)] = self.children
        self.assertEqual(command, ['uv', 'sync', '--quiet', '--script', self.script,
                                   '--reinstall-package', 'penguin-delivery-connector'])
        self.assertEqual(kwargs['env']['UV_HTTP_TIMEOUT'], '10')
        self.assertEqual(kwargs['env']['UV_HTTP_RETRIES'], '1')
        self.assertEqual(kwargs['env'].get('PATH'), os.environ.get('PATH'))
        # Captured, never on the screen, and never waiting for something typed.
        self.assertEqual(kwargs['stdout'], subprocess.PIPE)
        self.assertEqual(kwargs['stderr'], subprocess.PIPE)
        self.assertEqual(kwargs['stdin'], subprocess.DEVNULL)

    def test_the_uv_that_started_the_file_is_the_one_asked(self):
        """`uv run` gives its own path in UV: the same uv fetches, whatever PATH holds."""
        uv = os.path.join(self.dir, 'tools', 'uv.exe')
        with mock.patch.dict(os.environ, {'UV': uv}):
            self.main()
        self.assertEqual(self.children[0][0][0], uv)

    def test_the_commands_own_exit_status_is_returned_and_the_fetch_is_not_tried_twice(self):
        self.entry = FakeEntry(status=3)
        self.assertEqual(self.main(['status']), 3)
        self.assertEqual(len(self.children), 1)
        self.assertEqual(len(self.entry.calls), 1)
        self.answer = Done(1, stderr=b'refused')
        self.entry = FakeEntry(status=4)
        self.assertEqual(self.main(['status']), 4)
        self.assertEqual(len(self.children), 2)

    def test_the_settings_folder_is_beside_the_file_whatever_the_working_folder(self):
        elsewhere = os.path.join(self.dir, 'elsewhere')
        os.mkdir(elsewhere)
        before = os.getcwd()
        self.addCleanup(os.chdir, before)
        os.chdir(elsewhere)
        self.main()
        call = self.entry.calls[0]
        self.assertEqual(call['home'], os.path.join(self.folder, 'printer-connector'))
        self.assertEqual(call['script'], self.script)
        self.assertEqual(self.children[0][0][4], self.script)

    def test_ctrl_c_during_the_fetch_is_no_traceback(self):
        """A person who presses Ctrl-C while the code is fetched wants it to stop: status
        130, nothing run and nothing written."""
        self.answer = KeyboardInterrupt()
        self.assertEqual(self.main(), 130)
        self.assertEqual(self.imported, [])
        self.assertEqual(self.out.getvalue(), '')

    def test_ctrl_c_while_the_code_is_loaded_is_no_traceback(self):
        self.entry = KeyboardInterrupt()
        self.assertEqual(self.main(), 130)
        self.assertEqual(self.out.getvalue(), '')

    def test_no_copy_on_this_computer_and_no_fetch_is_a_sentence_with_the_reason(self):
        self.answer = Done(1, stderr=b'error: Request failed after 2 retries')
        self.entry = ModuleNotFoundError("No module named 'penguin_delivery_connector'")
        self.assertEqual(self.main(), 1)
        lines = self.out.getvalue().splitlines()
        self.assertRegex(lines[0], f'^{DATED}{re.escape(FALLBACK)}$')
        self.assertRegex(lines[1], f'^{DATED}Could not fetch the printer connector.s code, '
                                   'and there is no copy of it on this computer')
        self.assertIn(ADDRESS, lines[1])
        self.assertEqual(lines[2:], ['error: Request failed after 2 retries'])


class TestTheFile(unittest.TestCase):
    def test_the_metadata_block_names_the_lowest_uv(self):
        block = metadata(filled())
        self.assertEqual(block['tool']['uv']['required-version'], '>=0.8.14')
        self.assertEqual(block['requires-python'], '>=3.11,<3.15')
        self.assertEqual(block['dependencies'], [
            f'penguin-delivery-connector @ {ADDRESS}/connector/{WHEEL_NAME}'])

    def test_the_first_line_runs_the_file_with_uv(self):
        self.assertEqual(filled().splitlines()[0], '#!/usr/bin/env -S uv run --quiet --script')

    def test_the_filled_file_parses_and_names_the_address_where_the_code_reads_it(self):
        tree = ast.parse(filled())
        assigned = {node.targets[0].id: node.value.value for node in tree.body
                    if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)}
        self.assertEqual(assigned['ADDRESS'], ADDRESS)

    def test_the_placeholder_stands_only_inside_double_quotes(self):
        """The front server writes the address in where the placeholder stands. Each place
        is inside double quotes, in the metadata block's TOML and in Python alike, so an
        address of the strict form (no quote, no backslash) is written as it is."""
        text = TEMPLATE.read_text(encoding='utf-8')
        places = [m.start() for m in re.finditer(ADDRESS_PLACEHOLDER, text)]
        self.assertEqual(len(places), 2)
        for line in text.splitlines():
            if ADDRESS_PLACEHOLDER in line:
                self.assertRegex(line, f'"[^"]*{ADDRESS_PLACEHOLDER}[^"]*"')

    def test_the_file_uses_the_standard_library_only(self):
        tree = ast.parse(TEMPLATE.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                roots = [alias.name.split('.')[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                roots = [(node.module or '').split('.')[0]]
            else:
                continue
            for root in roots:
                self.assertIn(root, sys.stdlib_module_names)

    def test_the_file_names_no_command(self):
        """It does the same for every command: the command is what was typed, handed on."""
        tree = ast.parse(TEMPLATE.read_text(encoding='utf-8'))
        words = {node.value for node in ast.walk(tree)
                 if isinstance(node, ast.Constant) and isinstance(node.value, str)}
        for command in ('pair', 'run', 'status'):
            self.assertEqual([w for w in words if re.search(rf'\b{command}\b', w)], [])

    def test_the_file_holds_none_of_the_old_words_and_states_no_pins_version(self):
        text = TEMPLATE.read_text(encoding='utf-8')
        spec = importlib.util.spec_from_file_location('check_no_old_name', CHECK_NO_OLD_NAME)
        check = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(check)
        self.assertIsNone(check.OLD_NAME_RE.search(text))
        for word in ('python -m', '--backend', '--home', '--dev', 'pip install', 'PenguinCAM',
                     'penguincam', 'tarball'):
            self.assertNotIn(word, text)
        with open(CONNECTOR / 'pyproject.toml', 'rb') as fh:
            pins = tomllib.load(fh)['project']['dependencies']
        for pin in pins:
            name, version = pin.split('==')
            self.assertNotIn(version, text, pin)
            self.assertNotIn(name, text, pin)
