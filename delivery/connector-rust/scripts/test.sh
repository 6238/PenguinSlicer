#!/usr/bin/env bash
# The fast suite: the modules' own tests, then the programs run whole against a server on
# loopback, on Python's standard library. It reaches nothing: the lock file's libraries are
# there already (`make install`, or scripts/build.sh).
set -euo pipefail
cd "$(dirname "$0")/.."

python=$(command -v python3 || command -v python)
cargo test -q --locked --offline --features test-build --lib
cargo build -q --locked --offline --features test-build --bins
target=$(cargo metadata --locked --offline --no-deps --format-version 1 |
    "$python" -c 'import json, sys; print(json.load(sys.stdin)["target_directory"], end="")')
PENGUIN_TEST_PROGRAMS="$target/debug" "$python" tests/probe.py || true
PENGUIN_TEST_PROGRAMS="$target/debug" "$python" tests/run.py "$@"
