"""The connector runs wherever Python does: every platform-dependent choice with the platform
injected, the whole connector imported with the Unix-only modules made unimportable, and the
source checked for the calls Windows lacks.

No Windows machine is needed: the choices are functions of the platform name, and the
import test hides `pwd`, `grp`, `fcntl`, `termios` and `resource` the way Windows lacks
them."""
import ast
import os
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

import penguin_delivery_connector
from penguin_delivery_connector import __main__ as main_mod
from penguin_delivery_connector import config as cfg
from penguin_delivery_connector import paths

PACKAGE = os.path.dirname(os.path.abspath(penguin_delivery_connector.__file__))
UNIX_ONLY = ('pwd', 'grp', 'fcntl', 'termios', 'resource', 'syslog')


class TestTheHomeDirectory(unittest.TestCase):
    def test_windows_uses_local_app_data(self):
        home = paths.default_home(platform='win32', environ={'LOCALAPPDATA': r'C:\Users\x\AppData\Local'},
                                  expanduser=lambda p: r'C:\Users\x')
        self.assertEqual(home, os.path.join(r'C:\Users\x\AppData\Local', 'PenguinDelivery'))

    def test_windows_without_local_app_data_uses_the_user_folder(self):
        home = paths.default_home(platform='win32', environ={},
                                  expanduser=lambda p: r'C:\Users\x')
        self.assertEqual(home, os.path.join(r'C:\Users\x', 'PenguinDelivery'))

    def test_macos_and_linux_use_a_dot_folder_in_home(self):
        for platform in ('darwin', 'linux', 'freebsd14'):
            self.assertEqual(paths.default_home(platform=platform, environ={},
                                                expanduser=lambda p: '/home/x'),
                             '/home/x/.penguin-delivery')

    def test_everything_lives_in_the_one_home(self):
        home = paths.home_for('/data/pd')
        self.assertEqual((home.config, home.downloads),
                         ('/data/pd/config.toml', '/data/pd/downloads'))
        self.assertEqual(paths.home_for(None, '/x/y/c.toml').root, '/x/y')
        self.assertEqual(paths.home_for(None, None, platform='linux', environ={},
                                        expanduser=lambda p: '/h').root, '/h/.penguin-delivery')

    def test_the_commands_resolve_the_home(self):
        args = main_mod.build_parser().parse_args(['run', '--home', '/data/pd'])
        main_mod.resolve_paths(args)
        self.assertEqual((args.config, args.download_dir),
                         ('/data/pd/config.toml', '/data/pd/downloads'))
        args = types.SimpleNamespace(home=None, config='/etc/pd/config.toml')
        main_mod.resolve_paths(args)
        self.assertEqual(args.download_dir, os.path.join(os.path.abspath('/etc/pd'),
                                                         'downloads'))

    def test_the_default_config_path_is_in_the_default_home(self):
        self.assertEqual(cfg.DEFAULT_CONFIG_PATH,
                         os.path.join(paths.default_home(), 'config.toml'))

    def test_every_command_takes_home(self):
        for command in ('pair', 'run', 'status'):
            args = main_mod.build_parser().parse_args([command, '--home', 'h'])
            self.assertEqual(args.home, 'h')


class TestNothingUnixOnly(unittest.TestCase):
    def test_the_whole_connector_imports_with_the_unix_only_modules_missing(self):
        """Run in a fresh interpreter, so the hidden modules are hidden from the start."""
        blocked = ', '.join(repr(m) for m in UNIX_ONLY)
        program = (
            'import sys\n'
            f'for name in ({blocked},):\n'
            '    sys.modules[name] = None\n'
            'import importlib, pkgutil, penguin_delivery_connector as p\n'
            'for m in pkgutil.iter_modules(p.__path__):\n'
            '    importlib.import_module("penguin_delivery_connector." + m.name)\n'
            'from penguin_delivery_connector import __main__ as main\n'
            'main.build_parser().parse_args(["run", "--home", "x"])\n'
            'print("ok")\n')
        result = subprocess.run([sys.executable, '-I', '-c', program], capture_output=True,
                                text=True, timeout=None,
                                env={'PYTHONPATH': os.pathsep.join(sys.path)})
        self.assertEqual(result.stdout.strip(), 'ok', result.stderr)

    def test_the_source_uses_nothing_windows_lacks(self):
        forbidden_calls = {('os', 'geteuid'), ('os', 'getuid'), ('os', 'rename'),
                           ('os', 'fork'), ('os', 'killpg'), ('signal', 'SIGHUP'),
                           ('signal', 'SIGKILL'), ('signal', 'SIGUSR1'), ('os', 'getpgid')}
        for name in sorted(os.listdir(PACKAGE)):
            if not name.endswith('.py'):
                continue
            with open(os.path.join(PACKAGE, name), encoding='utf-8') as fh:
                source = fh.read()
            tree = ast.parse(source)
            for node in ast.walk(tree):
                if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                    self.assertNotIn((node.value.id, node.attr), forbidden_calls,
                                     f'{name}: {node.value.id}.{node.attr}')
                if isinstance(node, (ast.Import, ast.ImportFrom)) and node.col_offset == 0:
                    roots = ([a.name.split('.')[0] for a in node.names]
                             if isinstance(node, ast.Import)
                             else [(node.module or '').split('.')[0]])
                    for root in roots:
                        self.assertNotIn(root, UNIX_ONLY, f'{name} imports {root} at the top')

    def test_no_unix_path_is_written_into_the_source(self):
        # macOS's own tool, run only in system_check.py's darwin row, as that row's evidence.
        allowed = {('system_check.py', '/usr/bin/nc')}
        for name in sorted(os.listdir(PACKAGE)):
            if not name.endswith('.py'):
                continue
            with open(os.path.join(PACKAGE, name), encoding='utf-8') as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                if (isinstance(node, ast.Constant) and isinstance(node.value, str)
                        and node.value.startswith(('/etc/', '/var/', '/usr/', '/tmp/'))):
                    self.assertIn((name, node.value), allowed)

    def test_the_config_file_is_replaced_atomically_with_os_replace(self):
        """os.rename fails on Windows when the target exists; os.replace does not."""
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, ignore_errors=True)
        path = os.path.join(folder, 'config.toml')
        cfg.save_config(cfg.ConnectorConfig(token='first'), path=path)
        cfg.save_config(cfg.ConnectorConfig(token='second'), path=path)
        self.assertEqual(cfg.load_config(path).token, 'second')
        self.assertEqual(os.listdir(folder), ['config.toml'])
