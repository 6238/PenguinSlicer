"""Take the printers' fault tables from Orca's repository. Standard library only.

    python take_fault_tables.py        (or `make -C delivery fault-tables`)

Reads the tag of Orca's repository from `[tool.penguin-delivery] orca-fault-tables` in the
relay's `pyproject.toml`, lists `resources/hms` of the repository at that tag, fetches each
English table (`hms_en_<prefix>.json`, one for each model of Bambu Lab printer, the prefix
being the first three characters of its serial number) over HTTPS, and writes
`relay/penguin_delivery_relay/fault_tables/<prefix>.json` as

    {"orca": "<tag>", "print_error": {"<8 hex>": "<message>"},
     "health": {"<16 hex>": "<message>"}}

codes in capitals, keys sorted, an empty message kept as "". It keeps each code and its
English message and nothing else: no other language, no file of actions, none of Orca's
code. A table no longer listed is removed. Everything is fetched and checked before
anything is written, so a failure leaves the tables as they were; it exits 1 naming the
file or the address.
"""
import json
import pathlib
import re
import sys
import tomllib
import urllib.request

REPOSITORY = 'OrcaSlicer/OrcaSlicer'
HERE = pathlib.Path(__file__).resolve().parent
PYPROJECT = HERE.parent / 'relay' / 'pyproject.toml'
OUT = HERE.parent / 'relay' / 'penguin_delivery_relay' / 'fault_tables'
ENGLISH = re.compile(r'hms_en_([0-9A-Za-z]{3})\.json')
TABLE_FILE = re.compile(r'[0-9A-Za-z]{3}\.json')
# Orca's two lists in each file, and the length of the codes in each.
LISTS = (('device_error', 'print_error', 8), ('device_hms', 'health', 16))
FETCH_TIMEOUT_S = 60


class TakeError(Exception):
    """What stops the command; its text names the file or the address."""


def listing_url(tag):
    return f'https://api.github.com/repos/{REPOSITORY}/contents/resources/hms?ref={tag}'


def file_url(tag, name):
    return f'https://raw.githubusercontent.com/{REPOSITORY}/{tag}/resources/hms/{name}'


def fetch_https(url):
    with urllib.request.urlopen(url, timeout=FETCH_TIMEOUT_S) as response:
        return response.read()


def read_tag(pyproject):
    with open(pyproject, 'rb') as fh:
        settings = tomllib.load(fh)
    tag = settings.get('tool', {}).get('penguin-delivery', {}).get('orca-fault-tables')
    if not isinstance(tag, str) or not tag:
        raise TakeError(f'{pyproject} names no [tool.penguin-delivery] orca-fault-tables')
    return tag


def _get(fetch, url):
    try:
        return fetch(url)
    except OSError as exc:
        raise TakeError(f'could not fetch {url}: {exc}') from exc


def _table(name, body, tag):
    try:
        data = json.loads(body)['data']
        table = {'orca': tag}
        for orca_list, ours, length in LISTS:
            codes = {}
            for entry in data[orca_list]['en']:
                code, words = entry['ecode'], entry['intro']
                if (not isinstance(code, str) or len(code) != length
                        or not re.fullmatch(r'[0-9A-Fa-f]+', code)):
                    raise TakeError(f'{name}: {orca_list} holds the code {code!r}, '
                                    f'not {length} hexadecimal digits')
                if not isinstance(words, str):
                    raise TakeError(f'{name}: the message of {code} is not text')
                codes[code.upper()] = words
            table[ours] = codes
        return table
    except TakeError:
        raise
    except (ValueError, KeyError, TypeError) as exc:
        raise TakeError(f'{name} is not a table in the shape of Orca\'s: '
                        f'{type(exc).__name__}: {exc}') from exc


def take(tag, fetch=fetch_https):
    """Each model's table as the bytes to write, by prefix."""
    url = listing_url(tag)
    try:
        names = [e['name'] for e in json.loads(_get(fetch, url)) if e.get('type') == 'file']
    except TakeError:
        raise
    except (ValueError, TypeError, AttributeError, KeyError) as exc:
        raise TakeError(f'the listing at {url} is not a list of files') from exc
    tables = {}
    for name in sorted(names):
        match = ENGLISH.fullmatch(name)
        if match:
            table = _table(name, _get(fetch, file_url(tag, name)), tag)
            tables[match.group(1)] = (json.dumps(table, indent=1, sort_keys=True,
                                                 ensure_ascii=False) + '\n').encode('utf-8')
    if not tables:
        raise TakeError(f'the listing at {url} holds no English table (hms_en_<prefix>.json)')
    return tables


def write(tables, out):
    out = pathlib.Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for prefix, body in tables.items():
        (out / f'{prefix}.json').write_bytes(body)
    for path in out.iterdir():
        if TABLE_FILE.fullmatch(path.name) and path.stem not in tables:
            path.unlink()


def main(pyproject=PYPROJECT, out=OUT, fetch=fetch_https):
    try:
        tag = read_tag(pyproject)
        tables = take(tag, fetch)
    except TakeError as exc:
        print(f'take_fault_tables: {exc}', file=sys.stderr)
        return 1
    write(tables, out)
    print(f'{len(tables)} tables from Orca {tag}: {", ".join(sorted(tables))}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
