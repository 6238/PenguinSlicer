"""The connector's code, packed as one wheel for the front server to hand out
(contracts/relay-caller.md, "The connector's files").

`pack_connector(folder)` reads the connector's folder (`delivery/connector/`): the package
`penguin_delivery_connector/`, its `pyproject.toml` (the one pin of its dependencies) and the
template `connector.py`. It gives `ConnectorFiles`: the template's text, which the front
server fills with its address at `ADDRESS_PLACEHOLDER`; the wheel's file name, `WHEEL_NAME`;
the wheel's bytes; `code_of`, the code id; and `build_time`, the build time or None.

The wheel is written here with the standard library, not by a build tool: a source archive
would make `uv` fetch an unpinned build package on the user's computer. It holds every `.py`
of the package, a module the packing writes, `penguin_delivery_connector/_code_of.py`
(`CODE_OF = "<code id>"` and `BUILD_TIME = "<build time>"` or `None`), and its `dist-info`:
`METADATA` (the name, the placeholder version, the Python it needs and one `Requires-Dist`
for each pin of `pyproject.toml`), `WHEEL` and `RECORD` (the SHA-256 and size of each file).
Files go in sorted order, each with one fixed time, so two packings of one folder are the
same bytes. No tests, no caches and not `connector.py`.

What identifies the code a connector runs is its code id and its build time; the connector
has no version number. The **code id** (`code_of`) is the first twelve hexadecimal digits of
the SHA-256 of the package's files in sorted order, each name and its bytes. The **build
time** is the commit time, in UTC, of the last commit that changed those files, read from
the folder's git history when it is packed (`build_time_of`); it is None, and shown as not
known, when there is no history to read (no git, a folder outside a repository, a shallow
clone) or when the files differ from that commit, since a commit's time would then name code
other than the code packed. So it changes only when the code changes, and is the same on
every machine that packs that commit.

`WHEEL_VERSION` is a placeholder, never shown and never compared: a wheel's file name and
metadata must carry a version, and every `connector.py` ever downloaded names the wheel's
file by this one, so it never changes. A new deploy's code still reaches every connector at
its next start: `connector.py` fetches the wheel again at each start, and its bytes differ
whenever the code does, since they hold the code id.
"""

import base64
import hashlib
import io
import subprocess
import time
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path

#: The package and its project's name.
PACKAGE = 'penguin_delivery_connector'
PROJECT = 'penguin-delivery-connector'
#: The placeholder the wheel's file name and metadata must carry: fixed for good, never
#: shown, never compared (the module's docstring says why).
WHEEL_VERSION = '1.1.0'
#: The wheel's file name, which every `connector.py` names in its metadata block.
WHEEL_NAME = f'{PACKAGE}-{WHEEL_VERSION}-py3-none-any.whl'
#: What the front server replaces with its address in `connector.py`'s template.
ADDRESS_PLACEHOLDER = '__PENGUINSLICER_ADDRESS__'
#: The template's name in the connector's folder.
TEMPLATE = 'connector.py'
#: The module the packing writes into the wheel, and no folder holds.
CODE_OF_MODULE = f'{PACKAGE}/_code_of.py'
#: Every entry's time in the wheel: the earliest a zip file can hold.
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
DIST_INFO = f'{PACKAGE}-{WHEEL_VERSION}.dist-info'
#: The packed files, as a git pathspec relative to the connector's folder.
PACKED_PATHSPEC = f':(glob){PACKAGE}/*.py'
#: The longest one git command may take: a bound against a hang, never a wait.
GIT_BOUND_S = 10
#: The build time's form: UTC, to the second.
BUILD_TIME_FORM = '%Y-%m-%dT%H:%M:%SZ'


class ConnectorUnusable(Exception):
    """The connector's folder cannot be packed; the message names the folder and what is
    wrong. The front server does not start, as with a page folder it cannot use."""


@dataclass(frozen=True)
class ConnectorFiles:
    script_template: str
    wheel_name: str
    wheel: bytes
    code_of: str
    #: The build time (`BUILD_TIME_FORM`), or None when it is not known.
    build_time: str | None = None


def pack_connector(folder: Path, *, run=subprocess.run) -> ConnectorFiles:
    """Pack the connector's code from `folder`; raises ConnectorUnusable. `run` runs git
    for the build time (`build_time_of`)."""
    folder = Path(folder)
    modules = _modules(folder)
    project = _project(folder)
    template = _template(folder)
    code_of = _code_of(modules)
    build_time = build_time_of(folder, run=run)
    files = dict(modules)
    files[CODE_OF_MODULE] = (f'CODE_OF = "{code_of}"\n'
                             f'BUILD_TIME = {_python_text(build_time)}\n').encode('ascii')
    files[f'{DIST_INFO}/METADATA'] = _metadata(project).encode('utf-8')
    files[f'{DIST_INFO}/WHEEL'] = ('Wheel-Version: 1.0\nGenerator: penguinslicer\n'
                                   'Root-Is-Purelib: true\nTag: py3-none-any\n').encode('ascii')
    return ConnectorFiles(script_template=template, wheel_name=WHEEL_NAME,
                          wheel=_zipped(files), code_of=code_of, build_time=build_time)


def _python_text(value):
    return 'None' if value is None else f'"{value}"'


def build_time_of(folder, *, run=subprocess.run):
    """The build time of the package's files in `folder`: the commit time of the last commit
    that changed them, in UTC (`BUILD_TIME_FORM`), when the folder's git history is whole
    and the files are as that commit left them; else None. `run` is `subprocess.run`'s
    shape."""
    def git(*args):
        try:
            done = run(['git', '-C', str(folder), *args], stdin=subprocess.DEVNULL,
                       capture_output=True, text=True, timeout=GIT_BOUND_S)
        except (OSError, subprocess.SubprocessError):
            return None
        return done.stdout if done.returncode == 0 else None

    if (git('rev-parse', '--is-shallow-repository') or '').strip() != 'false':
        return None                 # no repository, no git, or a history cut short
    # Ignored files too: a `.py` an ignore rule hides is packed all the same.
    changed = git('status', '--porcelain', '--untracked-files=all', '--ignored', '--',
                  PACKED_PATHSPEC)
    if changed is None or changed.strip():
        return None                 # the files differ from the last commit
    stamp = (git('log', '-1', '--format=%ct', '--', PACKED_PATHSPEC) or '').strip()
    if not stamp.isdigit() or not stamp.isascii():
        return None                 # the files were never committed
    return time.strftime(BUILD_TIME_FORM, time.gmtime(int(stamp)))


def _modules(folder):
    """{name in the wheel: bytes} of every `.py` of the package, but a `_code_of.py` left in
    it, which the packing writes."""
    package = folder / PACKAGE
    if not package.is_dir():
        raise ConnectorUnusable(f'{folder} holds no {PACKAGE} folder to pack')
    modules = {}
    for path in sorted(package.glob('*.py')):
        name = f'{PACKAGE}/{path.name}'
        if name != CODE_OF_MODULE:
            modules[name] = _read(path, folder)
    if f'{PACKAGE}/__init__.py' not in modules:
        raise ConnectorUnusable(f'{folder}: {PACKAGE} has no __init__.py')
    return modules


def _project(folder):
    path = folder / 'pyproject.toml'
    try:
        project = tomllib.loads(_read(path, folder).decode('utf-8'))['project']
        version, python = project['version'], project['requires-python']
        pins = list(project['dependencies'])
    except (UnicodeDecodeError, tomllib.TOMLDecodeError, KeyError, TypeError) as error:
        raise ConnectorUnusable(f'{folder}: pyproject.toml cannot be read ({error})') from None
    if version != WHEEL_VERSION:
        raise ConnectorUnusable(f'{folder}: pyproject.toml names version {version}; the '
                                f'wheel carries the placeholder {WHEEL_VERSION} for good, '
                                'as every connector.py names its file')
    return {'requires-python': python, 'dependencies': pins}


def _template(folder):
    try:
        text = _read(folder / TEMPLATE, folder).decode('utf-8')
    except UnicodeDecodeError:
        raise ConnectorUnusable(f'{folder}: {TEMPLATE} is not UTF-8 text') from None
    if ADDRESS_PLACEHOLDER not in text:
        raise ConnectorUnusable(f'{folder}: {TEMPLATE} holds no {ADDRESS_PLACEHOLDER} for '
                                'the address')
    return text


def _read(path, folder):
    try:
        return path.read_bytes()
    except OSError as error:
        raise ConnectorUnusable(f'{folder}: {path.name} cannot be read '
                                f'({error.strerror or error})') from None


def _code_of(modules):
    digest = hashlib.sha256()
    for name in sorted(modules):
        data = modules[name]
        encoded = name.encode('utf-8')
        digest.update(len(encoded).to_bytes(4, 'big') + encoded)
        digest.update(len(data).to_bytes(8, 'big') + data)
    return digest.hexdigest()[:12]


def _metadata(project):
    lines = ['Metadata-Version: 2.1', f'Name: {PROJECT}', f'Version: {WHEEL_VERSION}',
             f'Requires-Python: {project["requires-python"]}']
    lines += [f'Requires-Dist: {pin}' for pin in project['dependencies']]
    return '\n'.join(lines) + '\n'


def _zipped(files):
    """The wheel: the package's files in sorted order, then the `dist-info`, RECORD last,
    each entry at FIXED_TIME."""
    order = sorted(files, key=lambda name: (name.startswith(DIST_INFO), name))
    record = io.StringIO()
    for name in order:
        data = files[name]
        digest = base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=')
        record.write(f'{name},sha256={digest.decode("ascii")},{len(data)}\n')
    record.write(f'{DIST_INFO}/RECORD,,\n')
    entries = [(name, files[name]) for name in order]
    entries.append((f'{DIST_INFO}/RECORD', record.getvalue().encode('utf-8')))
    out = io.BytesIO()
    with zipfile.ZipFile(out, 'w') as wheel:
        for name, data in entries:
            info = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            wheel.writestr(info, data)
    return out.getvalue()
