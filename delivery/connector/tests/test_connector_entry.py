"""The entry that `connector.py` calls (entry.py), and the commands as each system takes them
(commands.py).

The entry's call is frozen in every `connector.py` ever downloaded, so its keyword arguments
are read from the contract's example. Commands run through `__main__.main` with the clock,
the sleep and the screen injected; the printer link, the relay client and the run loop are
the tests' own."""
import ast
import inspect
import io
import json
import os
import pathlib
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
import unittest
from unittest import mock

import penguin_delivery_connector
from penguin_delivery_connector import __main__ as main_mod
from penguin_delivery_connector import commands as commands_module
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import entry
from penguin_delivery_connector import run_loop as rl
from penguin_delivery_connector import telemetry as tm
from penguin_delivery_connector.commands import Commands

from connector_fakes import FakeCheck, FakeClock, FakeRelay

PACKAGE = pathlib.Path(penguin_delivery_connector.__file__).parent
EXAMPLE = (PACKAGE.parents[2] / 'contracts' / 'examples' / 'connector-relay'
           / 'connector-entry.json')
ADDRESS = 'https://print.penguinslicer.example'


class FakeLink:
    """Stands in for printer.PrinterLink: a printer that answers at once."""

    def __init__(self, ip, serial, access_code, **kwargs):
        self.serial = serial
        self.kwargs = kwargs

    def connect(self):
        pass

    def disconnect(self):
        pass

    def snapshot(self):
        return {'state': 'idle', 'printer': {'model': 'H2S', 'name': self.kwargs.get('name'),
                                             'serial': self.serial}}


class EntryTestCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.home = os.path.join(self.dir, 'printer-connector')
        self.script = os.path.join(self.dir, 'connector.py')
        self.out = io.StringIO()
        self.clock = FakeClock()
        self.relay = FakeRelay(token='signed')
        self.relays_made = []
        self.loops = []

    def write_settings(self, **overrides):
        values = dict(backend_url=ADDRESS, printer_ip='10.0.0.42', printer_serial='01P00A',
                      access_code='12345678', connector_id='d3f8a61c09b27e450',
                      token='signed')
        values.update(overrides)
        cfg.save_config(cfg.ConnectorConfig(**values),
                        path=os.path.join(self.home, 'config.toml'))

    def main(self, argv, *, address=ADDRESS, commands=None, fetch=None, answers=()):
        """`__main__.main` as the entry calls it, with this test's clock, sleep and screen."""
        given = {'out': self.out, 'clock': self.clock, 'sleep': self.clock.sleep,
                 'wall': lambda: 1_789_300_000.0 + self.clock()}
        if argv[0] == 'pair':
            given['ask'] = iter(answers).__next__
        if argv[0] == 'run':
            given.update(download_dir=os.path.join(self.home, 'downloads'))

        def make_relay(*a, **kw):
            self.relays_made.append((a, kw))
            self.relay.token = kw.get('token')
            return self.relay

        def make_loop(config, client, printer, **kwargs):
            kwargs['executor'] = rl.InlineExecutor()
            kwargs['sleep'] = self._stop
            loop = rl.RunLoop(config, client, printer, **kwargs)
            self.loops.append(loop)
            return loop

        with mock.patch.object(main_mod, 'PrinterLink', FakeLink), \
             mock.patch.object(main_mod, 'discover', lambda **kw: []), \
             mock.patch.object(main_mod, 'RelayClient', make_relay), \
             mock.patch.object(main_mod, 'RunLoop', make_loop), \
             mock.patch.object(main_mod, 'run_check', FakeCheck()):
            return main_mod.main(argv, address=address, home=self.home,
                                 commands=commands or Commands(self.script, 'linux', True),
                                 fetch=fetch, **given)

    @staticmethod
    def _stop(seconds):
        raise KeyboardInterrupt


class TestTheEntrysCall(EntryTestCase):
    def test_the_entry_accepts_exactly_the_contracts_keyword_arguments(self):
        with open(EXAMPLE, encoding='utf-8') as handle:
            example = json.load(handle)
        parameters = inspect.signature(entry.run).parameters
        self.assertEqual(set(parameters), set(example))
        self.assertTrue(all(p.kind is inspect.Parameter.KEYWORD_ONLY and
                            p.default is inspect.Parameter.empty
                            for p in parameters.values()))
        seen = []
        with mock.patch.object(entry.connector_main, 'main',
                               lambda argv, **kw: seen.append((argv, kw)) or 3):
            self.assertEqual(entry.run(**example), 3)
        [(argv, given)] = seen
        self.assertEqual(argv, ['run'])
        self.assertEqual(given['address'], example['address'])
        self.assertEqual(given['home'], example['home'])
        self.assertEqual(given['fetch'], {'fetched': False,
                                          'fetch_error': example['fetch_error']})
        # The file's own name, as Windows names it, in the form this computer takes.
        self.assertIn("connector (1).py", given['commands'].pair)

    def test_the_entry_imports_every_module_before_it_runs_a_command(self):
        """`entry.MODULES` is every file of the package, and the printer library; each is
        imported before the command runs."""
        files = {f'penguin_delivery_connector.{path.stem}'
                 for path in PACKAGE.glob('*.py') if path.stem != '__init__'}
        files.add('penguin_delivery_connector')
        self.assertEqual(set(entry.MODULES) - {'bambulabs_api'}, files)
        self.assertIn('bambulabs_api', entry.MODULES)
        imported = []
        ran = []
        real = entry.importlib.import_module

        def record(name):
            imported.append(name)
            return real(name)

        with mock.patch.object(entry.importlib, 'import_module', record), \
             mock.patch.object(entry.connector_main, 'main',
                               lambda argv, **kw: ran.append(list(imported)) or 0):
            entry.run(address=ADDRESS, script=self.script, home=self.home, fetched=True,
                      fetch_error=None, argv=['status'])
        self.assertEqual(ran, [list(entry.MODULES)])

    def test_no_module_of_the_package_imports_inside_a_function(self):
        self.assertEqual(imports_inside_functions(PACKAGE), [])

    def test_the_scan_finds_a_planted_import_inside_a_function(self):
        planted = pathlib.Path(self.dir) / 'package'
        planted.mkdir()
        (planted / 'fine.py').write_text('import json\n\ndef f():\n    return json\n')
        (planted / 'late.py').write_text('def f():\n    if True:\n        from os import path\n'
                                         '    return path\n')
        self.assertEqual(imports_inside_functions(planted), ['late.py:3'])

    def test_the_package_has_no_installed_command(self):
        """`connector.py` is how a person starts the connector; the package installs no
        command of its own."""
        with open(PACKAGE.parent / 'pyproject.toml', 'rb') as handle:
            project = tomllib.load(handle)['project']
        self.assertNotIn('scripts', project)


def imports_inside_functions(folder):
    """`file:line` of every import statement inside a function of the `.py` files in
    `folder`."""
    found = []
    for path in sorted(pathlib.Path(folder).glob('*.py')):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                for inner in ast.walk(node):
                    if isinstance(inner, (ast.Import, ast.ImportFrom)):
                        found.append(f'{path.name}:{inner.lineno}')
    return sorted(set(found))


class TestTheCommandsForms(unittest.TestCase):
    def test_each_sentence_gives_the_command_in_the_form_the_system_takes(self):
        """Review Focus 4: the exact text of each form."""
        cases = (
            (r'C:\Users\Shop\Downloads\connector.py', 'win32', False,
             'uv run connector.py pair'),
            (r'C:\Users\Shop\Downloads\connector.py', 'win32', True,
             'uv run connector.py pair'),
            (r'C:\Users\Shop\Downloads\connector (1).py', 'win32', False,
             'uv run "connector (1).py" pair'),
            (r'C:\Users\Shop Mac\Téléchargements\connector.py', 'win32', False,
             'uv run connector.py pair'),
            ('/Users/shop/Downloads/connector.py', 'darwin', True, './connector.py pair'),
            ('/Users/shop/Downloads/connector.py', 'darwin', False,
             'uv run connector.py pair'),
            ('/Users/shop/Downloads/connector (1).py', 'darwin', True,
             "./'connector (1).py' pair"),
            ('/Users/shop/Downloads/connector (1).py', 'darwin', False,
             "uv run 'connector (1).py' pair"),
            ('/Users/shop/My Files/connector.py', 'darwin', True, './connector.py pair'),
            ('/home/shop/Téléchargements/connector.py', 'linux', True, './connector.py pair'),
            ('/home/shop/Téléchargements/connector.py', 'linux', False,
             'uv run connector.py pair'),
        )
        for script, platform, executable, pair in cases:
            with self.subTest(script=script, platform=platform, executable=executable):
                commands = Commands(script, platform, executable)
                self.assertEqual(commands.pair, pair)
                self.assertEqual(commands.run, pair[:-len('pair')] + 'run')
                self.assertEqual(commands.status, pair[:-len('pair')] + 'status')
                self.assertEqual(commands.say('pair'), f'`{pair}`')

    def test_a_name_no_quoting_carries_is_not_printed_and_the_sentence_says_to_rename(self):
        for name in ('connector$x.py', 'connector`x`.py', "connector'1'.py", 'conn"ector.py',
                     'connector%PATH%.py', 'connector\n.py'):
            for platform, executable, pair in (('win32', False, 'uv run connector.py pair'),
                                               ('darwin', True, './connector.py pair'),
                                               ('linux', False, 'uv run connector.py pair')):
                with self.subTest(name=name, platform=platform):
                    folder = 'C:\\Users\\Shop\\' if platform == 'win32' else '/home/shop/'
                    commands = Commands(folder + name, platform, executable)
                    self.assertEqual(commands.pair, pair)
                    self.assertEqual(commands.say('pair'),
                                     f'`{pair}` (rename this file to connector.py first)')

    def test_started_without_the_file_the_form_is_the_one_every_system_takes(self):
        self.assertEqual(commands_module.DEFAULT.pair, 'uv run connector.py pair')

    def test_the_entry_gives_the_execute_bit_it_finds(self):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        script = os.path.join(folder, 'connector.py')
        with open(script, 'w', encoding='utf-8') as handle:
            handle.write('')
        seen = []
        with mock.patch.object(entry.connector_main, 'main',
                               lambda argv, **kw: seen.append(kw['commands'].pair) or 0):
            entry.run(address=ADDRESS, script=script, home=folder, fetched=True,
                      fetch_error=None, argv=['status'])
            os.chmod(script, os.stat(script).st_mode | stat.S_IXUSR)
            entry.run(address=ADDRESS, script=script, home=folder, fetched=True,
                      fetch_error=None, argv=['status'])
        if sys.platform.startswith('win'):
            self.assertEqual(seen, ['uv run connector.py pair'] * 2)
        else:
            self.assertEqual(seen, ['uv run connector.py pair', './connector.py pair'])


class TestWhatTheCommandsSay(EntryTestCase):
    def test_a_missing_settings_file_names_the_pair_command_in_this_systems_form(self):
        windows = Commands(r'C:\Users\Shop\Downloads\connector (1).py', 'win32', False)
        self.assertEqual(self.main(['status'], commands=windows), 1)
        self.assertIn('Run `uv run "connector (1).py" pair` first.', self.out.getvalue())

    def test_pair_names_the_run_command_in_this_systems_form(self):
        self.assertEqual(self.main(['pair'], answers=['10.0.0.42', '01P00A', '12345678']), 0)
        self.assertIn('  `./connector.py run`', self.out.getvalue())

    def test_a_printer_that_named_nothing_is_said_without_a_gap(self):
        self.assertEqual(self.main(['pair'], answers=['10.0.0.42', '01P00A', '12345678']), 0)
        connected = [line for line in self.out.getvalue().splitlines()
                     if 'Connected to' in line]
        self.assertEqual(len(connected), 1, self.out.getvalue())
        self.assertNotIn('  ', connected[0].split('Connected to', 1)[1])

    def test_no_sentence_names_python_m_or_backend(self):
        """Every string of the package a person can read (not a docstring, not an option's
        own name), and the help of each command."""
        for path in sorted(PACKAGE.glob('*.py')):
            for line, text in readable_strings(path):
                with self.subTest(file=path.name, line=line):
                    self.assertNotIn('python -m', text)
                    self.assertNotIn('--backend', text)
        for argv in ([], ['pair'], ['run'], ['status']):
            out = io.StringIO()
            with mock.patch('sys.stdout', out), self.assertRaises(SystemExit):
                main_mod.build_parser().parse_args(argv + ['--help'])
            self.assertNotIn('python -m', out.getvalue())
            self.assertNotIn('--backend', out.getvalue())
            self.assertNotIn('--home', out.getvalue())


def readable_strings(path):
    """(line, text) of every string constant of a module but its docstrings and the first
    argument of `add_argument` (an option's own name)."""
    tree = ast.parse(path.read_text(encoding='utf-8'))
    skipped = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value,
                                                                     ast.Constant):
                skipped.add(id(body[0].value))
        if isinstance(node, ast.Call) and getattr(node.func, 'attr', '') == 'add_argument':
            skipped.update(id(arg) for arg in node.args[:1])
    return [(node.lineno, node.value) for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
            and id(node) not in skipped]


class TestTheAddress(EntryTestCase):
    def test_pair_takes_its_address_from_the_entry_and_asks_for_none(self):
        # Settings left by a pairing with another address, its token blanked by an unpairing:
        # the address written is the entry's, and only the printer is asked about.
        self.write_settings(backend_url='https://old.example', token='')
        self.assertEqual(self.main(['pair'], answers=['10.0.0.42', '01P00A', '12345678']), 0)
        written = cfg.load_config(os.path.join(self.home, 'config.toml'))
        self.assertEqual(written.backend_url, ADDRESS)
        # The three questions are the printer's, and the answers were each used once.
        self.assertEqual(
            [q for q in ('printer IP address: ', 'printer serial: ',
                         'printer LAN access code: ') if q in self.out.getvalue()],
            ['printer IP address: ', 'printer serial: ', 'printer LAN access code: '])
        self.assertIn(f'PenguinSlicer:  {ADDRESS}', self.out.getvalue())

    def test_run_refuses_settings_paired_to_another_address_and_says_how_to_pair(self):
        self.write_settings(backend_url='https://old.example')
        self.assertEqual(self.main(['run']), 2)
        text = ' '.join(self.out.getvalue().split())
        self.assertIn('are for PenguinSlicer at https://old.example, but this connector.py '
                      f'came from {ADDRESS}', text)
        self.assertIn('run `./connector.py pair --fresh`', text)
        # Nothing is asked of either address.
        self.assertEqual(self.relays_made, [])
        self.assertEqual(self.loops, [])

    def test_the_same_address_written_another_way_is_the_same(self):
        self.write_settings(backend_url='HTTPS://Print.PenguinSlicer.example/')
        self.assertEqual(self.main(['run']), 0)
        self.assertEqual(len(self.relays_made), 1)

    def test_a_fresh_pairing_for_another_address_offers_no_former_token(self):
        self.write_settings(backend_url='https://old.example', token='old-signed-token')
        self.assertEqual(self.main(['pair', '--fresh'],
                                   answers=['10.0.0.42', '01P00A', '12345678']), 0)
        written = cfg.load_config(os.path.join(self.home, 'config.toml'))
        self.assertEqual((written.backend_url, written.former_token), (ADDRESS, ''))

    def test_a_fresh_pairing_for_the_same_address_keeps_its_proof(self):
        self.write_settings(token='old-signed-token')
        self.main(['pair', '--fresh'], answers=['10.0.0.42', '01P00A', '12345678'])
        written = cfg.load_config(os.path.join(self.home, 'config.toml'))
        self.assertEqual(written.former_token, 'old-signed-token')


class TestASettingsFolderThatCannotBeWritten(EntryTestCase):
    def test_a_settings_folder_that_cannot_be_written_is_a_sentence(self):
        """Review Focus 4: a file where the folder should be, which no system lets a folder
        be made at; `pair` and `run` each say so in a sentence and exit, no traceback."""
        with open(self.home, 'w', encoding='utf-8') as handle:
            handle.write('not a folder')
        self.assertEqual(self.main(['pair'], answers=['10.0.0.42', '01P00A', '12345678']), 1)
        said = self.out.getvalue()
        self.assertIn(f'error: the settings folder {self.home} cannot be made or written to',
                      said)
        self.assertIn('Put connector.py in a folder you can write to', said)
        self.assertNotIn('Traceback', said)

    def test_run_with_a_downloads_folder_that_cannot_be_made_is_a_sentence(self):
        self.write_settings()
        with open(os.path.join(self.home, 'downloads'), 'w', encoding='utf-8') as handle:
            handle.write('not a folder')
        self.assertEqual(self.main(['run']), 1)
        self.assertIn(f'error: the settings folder {self.home} cannot be made or written to',
                      self.out.getvalue())
        self.assertEqual(self.loops, [])


class TestTheScreen(EntryTestCase):
    def test_a_printer_name_outside_the_consoles_code_page_does_not_stop_a_line(self):
        """A console whose code page has no Chinese letters (Windows' cp1252): `status`
        names the printer, and every line is written whole, the name escaped."""
        self.write_settings(printer_name='车间打印机 H2S')
        raw = io.BytesIO()
        console = io.TextIOWrapper(raw, encoding='cp1252', errors='strict')
        real_main = main_mod.main

        def main(argv, **kw):
            with mock.patch.object(main_mod, 'PrinterLink', FakeLink), \
                 mock.patch.object(main_mod, 'RelayClient',
                                   lambda *a, **k: _Pinging(token='signed')), \
                 mock.patch.object(main_mod, 'run_check', FakeCheck()):
                return real_main(argv, clock=self.clock, sleep=self.clock.sleep,
                                 wall=lambda: 1_789_300_000.0, **kw)

        with mock.patch.object(sys, 'stdout', console), \
             mock.patch.object(sys, 'stderr', io.TextIOWrapper(io.BytesIO(), 'cp1252')), \
             mock.patch.object(entry.connector_main, 'main', main):
            rc = entry.run(address=ADDRESS, script=self.script, home=self.home,
                           fetched=True, fetch_error=None, argv=['status'])
            console.flush()
        self.assertEqual(rc, 0)
        text = raw.getvalue().decode('cp1252')
        self.assertIn('printer: \\u8f66\\u95f4\\u6253\\u5370\\u673a H2S', text)
        self.assertIn('PenguinSlicer: answering', text)


class _Pinging(FakeRelay):
    def ping(self):
        return {'ok': True, 'waiting': False, 'online': True}


class TestConnectorStarted(EntryTestCase):
    def started(self):
        reports = [report for body, _token in self.relay.telemetry_bodies
                   for report in body['reports']]
        return [r for r in reports if r['event'] == 'connector_started'][0]['fields']

    def test_connector_started_carries_fetched_the_fetch_error_and_the_codes_mark(self):
        self.write_settings()
        error = ('error: Request failed after 2 retries\n  Caused by: Failed to fetch: '
                 f'`{ADDRESS}/connector/penguin_delivery_connector-1.1.0-py3-none-any.whl`\n'
                 f'  in {self.home}\n' + 'x' * 600)
        with mock.patch.object(main_mod, 'CODE_OF', 'abcdef012345'):
            self.assertEqual(self.main(['run'], fetch={'fetched': False,
                                                       'fetch_error': error}), 0)
        fields = self.started()
        self.assertIs(fields['fetched'], False)
        self.assertEqual(fields['code_of'], 'abcdef012345')
        self.assertEqual(len(fields['fetch_error']), tm.MAX_FETCH_ERROR_CHARS)
        self.assertTrue(fields['fetch_error'].startswith('error: Request failed after 2'))
        # Cleaned as every text of a report is: the settings folder is not named.
        self.assertNotIn(self.home, fields['fetch_error'])
        self.assertIn('<home>', fields['fetch_error'])

    def test_a_fetch_that_succeeded_says_so_and_no_error(self):
        self.write_settings()
        self.main(['run'], fetch={'fetched': True, 'fetch_error': None})
        fields = self.started()
        self.assertIs(fields['fetched'], True)
        self.assertNotIn('fetch_error', fields)

    def test_from_the_checkout_no_fetch_and_no_mark_are_reported(self):
        self.assertIsNone(penguin_delivery_connector.CODE_OF)
        self.write_settings()
        self.main(['run'])
        fields = self.started()
        for name in ('fetched', 'fetch_error', 'code_of'):
            self.assertNotIn(name, fields)

    def test_the_mark_is_read_from_the_packings_own_module(self):
        folder = pathlib.Path(self.dir) / 'wheel'
        shutil.copytree(PACKAGE, folder / 'penguin_delivery_connector',
                        ignore=shutil.ignore_patterns('__pycache__'))
        (folder / 'penguin_delivery_connector' / '_code_of.py').write_text(
            'CODE_OF = "fedcba987654"\n')
        program = ('import penguin_delivery_connector as p\n'
                   'from penguin_delivery_connector import __main__ as m\n'
                   'print(p.CODE_OF, m.CODE_OF)\n')
        done = subprocess.run(
            [sys.executable, '-I', '-c', f'import sys; sys.path.insert(0, {str(folder)!r})\n'
             + program], capture_output=True, text=True, timeout=60,
            env={'PYTHONPATH': os.pathsep.join(sys.path)})
        self.assertEqual(done.stdout.split(), ['fedcba987654', 'fedcba987654'], done.stderr)


if __name__ == '__main__':
    unittest.main()
