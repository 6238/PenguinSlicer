"""Whole recorded exchanges between the harness and a connector: `examples/*.jsonl`.

    .venv/bin/python tests/harness/recording.py        (in delivery/)

records them again from the Python connector; the change of the wire, or of what a connector
asks, that made this needed is then read in the diff. `play` plays one to a connector with no
relay, no printer and no shop, and fails at the first line that differs. Each line of a file
is one object:

| Key | Holds |
|---|---|
| `home` | The files of the settings folder before the first process, by name. The first line |
| `to` | A line of the harness's, its `home` left as `{home}`, and the `chunks` of an answer's body as `texts`, the text itself, which `play` encodes |
| `from` | A line of the connector's |
| `end` | The process was killed here. The next `to` goes to a new one, on the same folder |

The `line` tells are left out: what a connector says to a person is held by other tests. What
a connector makes up or says of itself (the id of a print it watches, its `instance`, its
`User-Agent`) is left as a word in braces. The relay's tokens and download addresses are
replaced by made-up ones, plain words that no search for secrets takes for one: a connector reads
a pairing out of a real token, and goes on without it when there is none."""

import base64
import json
import os
import re
import sys

if __name__ == '__main__':
    _tests = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    _delivery = os.path.dirname(_tests)
    sys.path[:0] = [_delivery, _tests, os.path.join(_delivery, 'relay', 'tests'),
                    os.path.join(_delivery, 'connector', 'tests'),
                    os.path.join(os.path.dirname(_delivery), 'test_support')]

from harness import wire

EXAMPLES = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'examples')
HOME = '{home}'
#: What each process, or each connector, says of itself: kept as these words.
SAID_OF_ITSELF = {'instance': '{instance}', 'User-Agent': '{user agent}'}
#: The id a connector makes up for a print it watches.
WATCH_ID = re.compile(r'^w[0-9a-f]{16}$')
#: The settings of time of the examples of a print, short so that the files are.
SECONDS = {'start_slow_seconds': 5, 'start_settle_seconds': 20}
MADE_UP_TOKEN = 'made-up-token'
MADE_UP_DOWNLOAD = '/printer/download/a-made-up-download-address'
KILL_POINTS = ('gate', 'noted', 'sent', 'marked')


def names():
    return sorted(name for name in os.listdir(EXAMPLES) if name.endswith('.jsonl'))


def read(name):
    with open(os.path.join(EXAMPLES, name), encoding='utf-8') as fh:
        return [json.loads(line) for line in fh]


def _as_kept(message, home):
    """A line of the wire as a file keeps it."""
    def kept(value, key=None):
        if key in SAID_OF_ITSELF:
            return SAID_OF_ITSELF[key]
        if key == 'X-PenguinSlicer-Abilities':
            return value.replace('prusa_link,prusa_models,', '')     # the Rust connector's alone
        if isinstance(value, dict):
            return {name: kept(inner, name) for name, inner in value.items()}
        if isinstance(value, list):
            return [kept(inner) for inner in value]
        if isinstance(value, str):
            return WATCH_ID.sub('{watch id}', value.replace(home, HOME))
        return value
    return kept(message)


# An answer's body goes over the wire in base64, which hides what it says and looks like a secret.

def _readable(message):
    if 'chunks' not in message:
        return message
    kept = dict(message)
    kept['texts'] = [base64.b64decode(chunk).decode() for chunk in kept.pop('chunks')]
    return kept


def _as_sent(message):
    if 'texts' not in message:
        return message
    sent = dict(message)
    sent['chunks'] = [base64.b64encode(text.encode()).decode() for text in sent.pop('texts')]
    return sent


# --- playing ---------------------------------------------------------------------------------

def play(name, home, start):
    """Play the example `name` to a connector started by `start` in the empty folder `home`."""
    lines = read(name)
    for file, text in lines[0]['home'].items():
        with open(os.path.join(home, file), 'w', encoding='utf-8') as fh:
            fh.write(text)
    process = None
    try:
        for number, line in enumerate(lines[1:], 2):
            if 'end' in line:
                process.end()
                process = None
            elif 'to' in line:
                if process is None:
                    process = wire.Process(start, answers={})
                process.send_line(json.dumps(_as_sent(line['to'])).replace(HOME, home))
            else:
                said = next(message for message in iter(process.next_line, None)
                            if message.get('tell') != 'line')
                said = _as_kept(said, home)
                if said.get('tell') == 'hello':
                    said['connector'] = line['from']['connector']
                assert said == line['from'], (f'{name}, line {number}: said\n{json.dumps(said)}'
                                              f'\nand not\n{json.dumps(line["from"])}')
    finally:
        if process is not None:
            process.end()


# --- recording -------------------------------------------------------------------------------

class _Recorder:
    def __init__(self, home, files):
        self.home = str(home)
        self.lines = [{'home': files}]
        self.said = {}                  # what is written in the place of what

    def __call__(self, arrow, line):
        message = json.loads(line)
        if message.get('tell') != 'line':
            kept = _as_kept(_readable(message), self.home)
            self.lines.append({'to' if arrow == '→' else 'from': kept})

    def ended(self):
        self.lines.append({'end': True})

    def write(self, name):
        text = [self._replaced(json.dumps(line, ensure_ascii=False)) + '\n' for line in self.lines]
        with open(os.path.join(EXAMPLES, name), 'w', encoding='utf-8') as fh:
            fh.writelines(text)

    def _replaced(self, text):
        for real, written in self.said.items():
            text = text.replace(real, written)
        return text


def record(folder):
    """Every example, each in a folder of its own under `folder`."""
    from harness.process_shop import ProcessShop
    from link_faults import ConnectorDied

    def die():
        raise ConnectorDied()

    def files(home):
        return {'config.toml': (home / 'config.toml').read_text()}

    def shop_in(name, **kwargs):
        home = folder / name
        home.mkdir()
        shop = ProcessShop(home, start=wire.python_connector(), **kwargs)
        shop.printer.print_seconds = 5
        return shop

    os.makedirs(EXAMPLES, exist_ok=True)
    # Pairing, a printer added, and the end by `close`. The recorder is there from the first
    # line, so the shop is given one that knows its folder beforehand.
    home = folder / 'pairing'
    recorder = _Recorder(home, None)
    shop = shop_in('pairing', record=recorder)
    recorder.lines[0]['home'] = {'config.toml': _settings_at_first(home)}
    shop.online()
    shop.process.close()
    recorder.said[shop.config.token] = MADE_UP_TOKEN
    recorder.write('pairing-and-a-printer-added.jsonl')

    for point in (None, *KILL_POINTS):
        shop = shop_in(point or 'print', points=KILL_POINTS, seconds=SECONDS)
        shop.online()
        token = shop.config.token
        # The connector starts again from its folder: the example is of the print alone.
        recorder = _Recorder(shop.tmp_path, files(shop.tmp_path))
        shop._record = recorder
        shop.restart_connector()
        shop.drive(6)
        if point is not None:
            shop.at_point(point, die)
            restart = shop.restart_connector

            def restart_noted(restart=restart, recorder=recorder):
                recorder.ended()
                restart()

            shop.restart_connector = restart_noted
        job = shop.send()
        assert shop.drive(900, lambda: shop.final(job))
        shop.drive(6)
        shop.process.close()
        recorder.said[token] = MADE_UP_TOKEN
        for _method, path in shop.link.delivered:
            if path.startswith('/printer/download/'):
                recorder.said[path] = MADE_UP_DOWNLOAD
        recorder.write('one-print.jsonl' if point is None else f'killed-at-{point}.jsonl')


def _settings_at_first(home):
    """The settings file as `ProcessShop` writes it for a connector never paired."""
    from penguin_delivery_connector.config import ConnectorConfig, save_config

    from link_faults import BASE
    from service_fakes import CONNECTOR

    path = str(home / 'first.toml')
    save_config(ConnectorConfig(backend_url=BASE, connector_id=CONNECTOR, path=path))
    with open(path, encoding='utf-8') as fh:
        return fh.read()


if __name__ == '__main__':
    import pathlib
    import tempfile

    with tempfile.TemporaryDirectory() as made:
        record(pathlib.Path(made))
