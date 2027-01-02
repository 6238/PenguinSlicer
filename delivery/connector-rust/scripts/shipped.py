#!/usr/bin/env python3
"""Hold a built file of the printer connector to what users may get: nothing of the feature
`test-build` is in it, and it holds PenguinSlicer's public keys (public-keys.txt), one at least, without
which it could never take an update.

    shipped.py <file>        says what is wrong and ends with 1, or says nothing

scripts/build.sh runs it on every file it builds. tests/test_shipped.py shows that it finds each
part in a program that has it."""

import base64
import binascii
import sys
from pathlib import Path

KEYS = Path(__file__).resolve().parents[1] / "public-keys.txt"
#: What an Ed25519 public key of minisign begins with, and its length.
ED25519, KEY_BYTES = b"Ed", 42

#: A text that each part of the test build leaves in a program that holds it.
TEST_ONLY = {
    b"the harness went away without close": "the test build's end of the wire (src/wire.rs)",
    b"PENGUIN_CONNECTOR_LIMITS": "the variable that takes the limits away (src/limits.rs)",
    b"PENGUIN_CONNECTOR_PUBLIC_KEYS": "the variable that gives it a test's public keys (src/signed.rs)",
}


def wrong(data):
    """What the program of these bytes holds and may not."""
    return [what for text, what in TEST_ONLY.items() if text in data]


def is_key(line):
    try:
        key = base64.b64decode(line, validate=True)
    except (binascii.Error, ValueError):
        return False
    return len(key) == KEY_BYTES and key.startswith(ED25519)


def keyless(data, text):
    """What keeps the program of these bytes from taking an update signed with each key of `text`, the
    words of public-keys.txt."""
    lines = [line.strip() for line in text.splitlines()]
    keys = [line for line in lines if line and not line.startswith("#")]
    return ([] if keys else ["there is no public key in public-keys.txt"]) + [
        f"the line {key!r} of public-keys.txt is no public key that `minisign -G -E` wrote"
        for key in keys if not is_key(key)] + [
        f"it does not hold the public key {key}" for key in keys if key.encode() not in data]


def main(path):
    data = Path(path).read_bytes()
    found = [f"it holds {what}" for what in wrong(data)] + keyless(data, KEYS.read_text("utf-8"))
    for what in found:
        print(f"shipped.py: {path} is not for release: {what}", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
