#!/usr/bin/env bash
# The program for the joined suite, out/for-joined: compiled as the released files are, with the
# feature `test-build`, which knows PENGUIN_CONNECTOR_LIMITS (src/limits.rs).
set -euo pipefail
cd "$(dirname "$0")/.."

cargo build -q --release --locked --offline --features test-build --bin penguinslicer-connector
target=$(cargo metadata --locked --offline --no-deps --format-version 1 |
    python3 -c 'import json, sys; print(json.load(sys.stdin)["target_directory"], end="")')
mkdir -p out
cp "$target/release/penguinslicer-connector" out/for-joined
