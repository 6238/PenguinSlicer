"""The connector's code, packed as one wheel for the front server to hand out
(contracts/relay-caller.md, "The connector's files").

`pack_connector(folder)` reads the connector's folder (`delivery/connector/`): the package
`penguin_delivery_connector/`, its `pyproject.toml` (the one pin of its dependencies) and the
template `connector.py`. It gives `ConnectorFiles`: the template's text, which the front
server fills with its address at `ADDRESS_PLACEHOLDER`; the wheel's file name, `WHEEL_NAME`;
the wheel's bytes; and `code_of`, the mark of the code.

The wheel is written here with the standard library, not by a build tool: a source archive
would make `uv` fetch an unpinned build package on the user's computer. It holds every `.py`
of the package, a module the packing writes, `penguin_delivery_connector/_code_of.py`
(`CODE_OF = "<code_of>"`), and its `dist-info`: `METADATA` (the name, the version, the Python
it needs and one `Requires-Dist` for each pin of `pyproject.toml`), `WHEEL` and `RECORD` (the
SHA-256 and size of each file). Files go in sorted order, each with one fixed time, so two
packings of one folder are the same bytes. No tests, no caches and not `connector.py`.

`code_of` is the first twelve hexadecimal digits of the SHA-256 of the package's files in
sorted order, each name and its bytes. The connector's `connector_started` report carries the
`CODE_OF` its wheel holds, so a line of the log says whether a connector runs the code this
deploy serves. The version is 1.1.0 for good: `uv` refuses a wheel whose file name does not
carry its real version, and every `connector.py` ever downloaded names this file.
"""

import base64
import hashlib
import io
import tomllib
import zipfile
from dataclasses import dataclass
from pathlib import Path

#: The package, its project's name and its version, for good.
PACKAGE = 'penguin_delivery_connector'
PROJECT = 'penguin-delivery-connector'
VERSION = '1.1.0'
#: The wheel's file name, which every `connector.py` names in its metadata block.
WHEEL_NAME = f'{PACKAGE}-{VERSION}-py3-none-any.whl'
#: What the front server replaces with its address in `connector.py`'s template.
ADDRESS_PLACEHOLDER = '__PENGUINSLICER_ADDRESS__'
#: The template's name in the connector's folder.
TEMPLATE = 'connector.py'
#: The module the packing writes into the wheel, and no folder holds.
CODE_OF_MODULE = f'{PACKAGE}/_code_of.py'
#: Every entry's time in the wheel: the earliest a zip file can hold.
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
DIST_INFO = f'{PACKAGE}-{VERSION}.dist-info'


class ConnectorUnusable(Exception):
    """The connector's folder cannot be packed; the message names the folder and what is
    wrong. The front server does not start, as with a page folder it cannot use."""


@dataclass(frozen=True)
class ConnectorFiles:
    script_template: str
    wheel_name: str
    wheel: bytes
    code_of: str


def pack_connector(folder: Path) -> ConnectorFiles:
    """Pack the connector's code from `folder`; raises ConnectorUnusable."""
    folder = Path(folder)
    modules = _modules(folder)
    project = _project(folder)
    template = _template(folder)
    code_of = _code_of(modules)
    files = dict(modules)
    files[CODE_OF_MODULE] = f'CODE_OF = "{code_of}"\n'.encode('ascii')
    files[f'{DIST_INFO}/METADATA'] = _metadata(project).encode('utf-8')
    files[f'{DIST_INFO}/WHEEL'] = ('Wheel-Version: 1.0\nGenerator: penguinslicer\n'
                                   'Root-Is-Purelib: true\nTag: py3-none-any\n').encode('ascii')
    return ConnectorFiles(script_template=template, wheel_name=WHEEL_NAME,
                          wheel=_zipped(files), code_of=code_of)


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
    if version != VERSION:
        raise ConnectorUnusable(f'{folder}: pyproject.toml names version {version}; the '
                                f'connector is {VERSION} for good, as every connector.py '
                                'names its wheel')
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
    lines = ['Metadata-Version: 2.1', f'Name: {PROJECT}', f'Version: {VERSION}',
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
