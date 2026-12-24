#!/usr/bin/env python3
"""Hold a built file of the printer connector to what users may get: nothing of the feature
`test-build` is in it.

    shipped.py <file>        says what is wrong and ends with 1, or says nothing

scripts/build.sh runs it on every file it builds. tests/test_shipped.py shows that it finds each
part in a program that has it."""

import sys
from pathlib import Path

#: A text that each part of the test build leaves in a program that holds it.
TEST_ONLY = {
    b"the harness went away without close": "the test build's end of the wire (src/wire.rs)",
    b"PENGUIN_CONNECTOR_LIMITS": "the variable that takes the limits away (src/limits.rs)",
}


def wrong(data):
    """What the program of these bytes holds and may not."""
    return [what for text, what in TEST_ONLY.items() if text in data]


def main(path):
    found = wrong(Path(path).read_bytes())
    for what in found:
        print(f"shipped.py: {path} holds {what}", file=sys.stderr)
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
