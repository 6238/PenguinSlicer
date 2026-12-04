"""Static checks on the connector's package: its one pin of its dependencies, its version and
User-Agent, and what it may import."""
import ast
import os
import shutil
import sys
import tomllib
import unittest

import penguin_delivery_connector

CONNECTOR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PACKAGE = os.path.dirname(os.path.abspath(penguin_delivery_connector.__file__))

# Left behind by tools, never part of the connector's source: hidden files and folders
# (.DS_Store, .pytest_cache), compiled files, and editors' swap, backup and lock files.
_NOT_SOURCE_DIRS = {'__pycache__'}
_NOT_SOURCE_SUFFIXES = ('.pyc', '.pyo', '.swp', '.swo', '.swx', '~', '.bak', '.orig', '.tmp')


def _is_source(name):
    return not (name.startswith('.') or name.startswith('#') or name.startswith('~$')
                or name.endswith(_NOT_SOURCE_SUFFIXES))


def files_stating_a_version(folder, versions):
    """(offending, checked): the connector's source files under `folder` that name one of
    `versions`, and every file looked at, both relative to `folder`. pyproject.toml, the
    one pin, is left out. Files are searched as bytes, never decoded, so a file that is not
    UTF-8 text can neither fail the check nor hide a version from it."""
    needles = [v.encode('ascii') for v in versions]
    offending, checked = [], []
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if d not in _NOT_SOURCE_DIRS and _is_source(d))
        for name in sorted(files):
            path = os.path.join(root, name)
            relative = os.path.relpath(path, folder)
            if relative == 'pyproject.toml' or not _is_source(name):
                continue
            checked.append(relative)
            with open(path, 'rb') as fh:
                data = fh.read()
            if any(needle in data for needle in needles):
                offending.append(relative)
    return offending, checked


class TestPackageMetadata(unittest.TestCase):
    def test_every_dependency_is_pinned_exactly_in_pyproject(self):
        """connector/pyproject.toml is the one place an upstream version is stated."""
        with open(os.path.join(CONNECTOR, 'pyproject.toml'), 'rb') as fh:
            declared = tomllib.load(fh)['project']['dependencies']
        self.assertEqual(sorted(d.split('==')[0] for d in declared),
                         ['bambulabs_api', 'paho-mqtt', 'pillow', 'requests', 'tomli-w'])
        for dependency in declared:
            self.assertRegex(dependency, r'^[A-Za-z0-9_.-]+==\d+(\.\d+)*$')

    def test_no_other_file_of_the_connector_states_an_upstream_version(self):
        """Every file of the connector's source, fixtures included: a fixture that names a
        version goes stale on the next upgrade without anything failing."""
        with open(os.path.join(CONNECTOR, 'pyproject.toml'), 'rb') as fh:
            pins = tomllib.load(fh)['project']['dependencies']
        versions = [p.split('==')[1] for p in pins]
        offending, checked = files_stating_a_version(CONNECTOR, versions)
        self.assertEqual(offending, [])
        self.assertIn(os.path.join('tests', 'fixtures', 'h2s_status.json'), checked)
        self.assertIn(os.path.join('penguin_delivery_connector', 'printer.py'), checked)

    def test_a_stray_binary_or_editor_file_neither_fails_nor_hides_the_check(self):
        """A macOS .DS_Store, an editor's swap file or a backup is not the connector's source:
        it is skipped, whatever bytes it holds. A file that IS source but not UTF-8 text is
        searched as bytes, so it can neither fail the check by not decoding nor hide a
        version by being binary."""
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            shutil.copytree(CONNECTOR, os.path.join(folder, 'connector'),
                            ignore=shutil.ignore_patterns('__pycache__'))
            copy = os.path.join(folder, 'connector')
            # Built here so this very file does not name it.
            probe = '.'.join(['97', '31', '53'])
            stray = b'\x00\x00\x00\x01Bud1\xff\xfe ' + probe.encode() + b' \x80'
            for name in ('.DS_Store', os.path.join('tests', '.test_x.py.swp'),
                         os.path.join('penguin_delivery_connector', 'run_loop.py~'),
                         os.path.join('tests', '#scratch#')):
                with open(os.path.join(copy, name), 'wb') as fh:
                    fh.write(stray)
            self.assertEqual(files_stating_a_version(copy, [probe])[0], [])
            # A binary that is part of the source and names the version is still caught.
            with open(os.path.join(copy, 'tests', 'fixtures', 'capture.bin'), 'wb') as fh:
                fh.write(stray)
            self.assertEqual(files_stating_a_version(copy, [probe])[0],
                             [os.path.join('tests', 'fixtures', 'capture.bin')])

    def test_only_printer_py_talks_to_the_printer_library(self):
        """The seam: a change in bambulabs_api is absorbed in printer.py alone."""
        for name in sorted(os.listdir(PACKAGE)):
            if not name.endswith('.py') or name == 'printer.py':
                continue
            with open(os.path.join(PACKAGE, name), encoding='utf-8') as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    self.assertNotIn('bambulabs_api', [a.name for a in node.names], name)
                elif isinstance(node, ast.ImportFrom):
                    self.assertNotEqual((node.module or '').split('.')[0], 'bambulabs_api',
                                        name)

    def test_the_versions_agree(self):
        with open(os.path.join(CONNECTOR, 'pyproject.toml'), 'rb') as fh:
            self.assertEqual(tomllib.load(fh)['project']['version'],
                             penguin_delivery_connector.VERSION)
        self.assertEqual(penguin_delivery_connector.VERSION, '1.1.0',
                         'the version is 1.1.0 for good: uv refuses a wheel whose file name '
                         'does not carry its real version, and every connector.py ever '
                         'downloaded names penguin_delivery_connector-1.1.0-py3-none-any.whl; '
                         'CODE_OF says which code runs')

    def test_the_template_names_no_upstream_version(self):
        """`connector.py`, the template the front server fills, is walked by the guard
        above like every file of the connector's folder: a pin's version written into it is
        caught. Planted here in a copy, since the template names none."""
        import tempfile
        with open(os.path.join(CONNECTOR, 'pyproject.toml'), 'rb') as fh:
            pins = tomllib.load(fh)['project']['dependencies']
        versions = [p.split('==')[1] for p in pins]
        with tempfile.TemporaryDirectory() as folder:
            copy = os.path.join(folder, 'connector')
            shutil.copytree(CONNECTOR, copy, ignore=shutil.ignore_patterns('__pycache__'))
            template = os.path.join(copy, 'connector.py')
            offending, checked = files_stating_a_version(copy, versions)
            self.assertNotIn('connector.py', offending)
            pin = next(p for p in pins if p.startswith('requests=='))
            with open(template, 'a', encoding='utf-8') as fh:
                fh.write(f'# {pin}\n')
            offending, checked = files_stating_a_version(copy, versions)
            self.assertIn('connector.py', checked)
            self.assertEqual(offending, ['connector.py'])

    def test_the_user_agent_names_the_version(self):
        self.assertEqual(penguin_delivery_connector.USER_AGENT,
                         f'penguinslicer-connector/{penguin_delivery_connector.VERSION}')

    def test_the_connector_imports_only_itself_the_standard_library_and_its_pins(self):
        """It runs on the connector's computer, where nothing else is installed: never the relay,
        never Flask."""
        # paho is the printer library's MQTT client, pinned beside it; the connection check
        # logs in with it on its own (connection_check.py).
        allowed = {'penguin_delivery_connector', 'requests', 'tomli_w', 'bambulabs_api', 'paho'}
        for name in sorted(os.listdir(PACKAGE)):
            if not name.endswith('.py'):
                continue
            with open(os.path.join(PACKAGE, name), encoding='utf-8') as fh:
                tree = ast.parse(fh.read())
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    roots = [alias.name.split('.')[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0:
                    roots = [node.module.split('.')[0]]
                else:
                    continue
                for root in roots:
                    self.assertTrue(root in allowed or root in sys.stdlib_module_names,
                                    f'{name} imports {root}')
