#!/usr/bin/env bash
# Run printer delivery's tests of the relay and the connector together (delivery/tests/) with the
# Rust test build: the connector is a process, and the test moves the one clock. With them go the
# tests of this folder that need the Python connector's packages (tests/with_packages/). All need the
# Python packages of delivery/uv.lock, so the build workflow gives them a job of their own, which
# makes no released file. On Mac and Linux: the harness waits for a process in a way Windows has
# not (`select.poll`).
set -euo pipefail
cd "$(dirname "$0")/.."

# The version of uv that reads the lock file; a computer that has one uses its own.
if ! command -v uv >/dev/null; then
    tools=$(mktemp -d)
    trap 'rm -rf "${tools:?}"' EXIT
    python3 -m venv "$tools/uv"
    "$tools/uv/bin/pip" install --quiet --disable-pip-version-check uv==0.8.14
    PATH="$tools/uv/bin:$PATH"
fi

if [ -n "${CI:-}" ]; then
    compiler=$(sed -n 's/^channel = "\(.*\)"/\1/p' rust-toolchain.toml)
    rustup toolchain install "$compiler" --profile minimal --no-self-update
fi
cargo fetch --locked
cargo build -q --locked --offline --features test-build --bin connector-test-build
target=$(cargo metadata --locked --offline --no-deps --format-version 1 |
    python3 -c 'import json, sys; print(json.load(sys.stdin)["target_directory"], end="")')
cd ..
uv sync --quiet --frozen
export PENGUIN_TEST_CONNECTOR="$target/debug/connector-test-build"
# Without it every one of these would pass on the Python connector.
said=$("$PENGUIN_TEST_CONNECTOR" </dev/null 2>/dev/null || true)
[[ "$said" == *'"connector":"rust"'* ]]
# On a Mac nothing ends a stuck test (test_support/slow_and_stuck.py): the log then says where it stood after a
# minute, which ends nothing.
uv run --quiet --frozen pytest -q -n "${WORKERS:-3}" -o faulthandler_timeout=60 \
    -m "not threads and not simulator and not properties and not uv" tests connector-rust/tests/with_packages
