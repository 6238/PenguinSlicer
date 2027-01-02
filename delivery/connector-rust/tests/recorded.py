"""What a program of `programs/` is to say after each step it is given, held in `fixtures/recorded/`.

A record is one file of JSON lines: first a digest of the steps, then for each step after which something
changed its number and what changed, each value under its place. So a change on purpose shows in the
record as the lines it touches. To write every record again, run

    WRITE_RECORDED=1 make -C delivery/connector-rust test

and read what git shows as changed: each line is something the connector now does otherwise."""

import json
import os
import subprocess
from hashlib import sha256
from pathlib import Path

from programs import EXE

FOLDER = Path(__file__).parent / "fixtures" / "recorded"
WRITE = "WRITE_RECORDED"
#: A longer text or list is recorded by its beginning, its length and its digest.
MOST_TEXT, MOST_ITEMS = 200, 20


def digest(value):
    return sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()[:10]


def short(value):
    """The value with its long texts and lists cut, each to be told from any other."""
    if isinstance(value, str) and len(value) > MOST_TEXT:
        return f"{value[:60]}… {len(value)} {digest(value)}"
    if isinstance(value, list):
        if len(value) > MOST_ITEMS:
            return [*short(value[:3]), f"… {len(value)} {digest(value)}"]
        return [short(item) for item in value]
    if isinstance(value, dict):
        return {name: short(item) for name, item in value.items()}
    return value


def digests(said):
    """Each part of what was said by its digest alone, for the many steps of a test that draws them."""
    return {name: digest(value) if value else value for name, value in said.items()}


def _places(value, place=""):
    if isinstance(value, dict) and value:
        for name, item in sorted(value.items()):
            yield from _places(item, f"{place}/{name}")
    else:
        yield place[1:], json.dumps(value, ensure_ascii=False, sort_keys=True)


def _lines(steps, said):
    """The record of these steps."""
    yield json.dumps({"steps": digest(steps)})
    before = {}
    for number, one in enumerate(said):
        now = dict(_places(one))
        changed = [f"{json.dumps(place)}: {value}" for place, value in now.items() if before.get(place) != value]
        gone = [place for place in before if place not in now]
        if changed or gone:
            yield f"[{number}, {{{', '.join(changed)}}}{', ' + json.dumps(gone) if gone else ''}]"
        before = now


def said_by(test, program, steps, first=()):
    """What the program says after each step; `first` are lines it is given before them, and says nothing of."""
    path = Path(os.environ["PENGUIN_TEST_PROGRAMS"]) / (program + EXE)
    given = "".join(json.dumps(line) + "\n" for line in [*first, *steps])
    # Lines are dated on this computer's clock. Windows takes no zone from here: the build workflow's is UTC.
    ran = subprocess.run([path], input=given.encode(), capture_output=True, env={**os.environ, "TZ": "UTC0"})
    test.assertEqual(ran.returncode, 0, ran.stderr.decode()[-2000:])
    # Not `splitlines`: a line holds what Python takes for a line's end.
    said = [json.loads(line) for line in ran.stdout.decode().split("\n")[:-1]]
    test.assertEqual(len(said), len(steps))
    return said


def hold(test, name, steps, said, shown=short):
    """Hold what was said after the steps to the record `name`, each as `shown` shows it."""
    file = FOLDER / f"{name}.jsonl"
    lines = list(_lines(steps, [shown(one) for one in said]))
    if os.environ.get(WRITE):
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    test.assertTrue(file.exists(), f"there is no record {name}: {__name__}.py says how to write it")
    recorded = file.read_text(encoding="utf-8").split("\n")[:-1]
    test.assertEqual(lines[0], recorded[0], f"{name}: the steps played are not those recorded")
    for now, held in zip(lines[1:], recorded[1:]):
        if now != held:
            number = min(json.loads(now)[0], json.loads(held)[0])
            test.fail(f"{name}, after step {number}, {str(steps[number])[:300]}:\nnow      {now[:3000]}\n"
                      f"recorded {held[:3000]}\nIt said {json.dumps(said[number])[:3000]}")
    test.assertEqual(len(lines), len(recorded), f"{name}: one is longer")
