#!/usr/bin/env bash
# Build one system's file of the printer connector and test the code it is built of:
#
#   scripts/build.sh mac|windows|linux --release    in out/, as it is released
#   scripts/build.sh here                           in out/, for this computer alone
#
# The build workflow calls the first form with these words for the commit it was given, however
# old, so the form never changes. Everything a build needs beyond the compiler and Python it
# gets here, at the versions named here, in rust-toolchain.toml and in Cargo.lock.
set -euo pipefail
cd "$(dirname "$0")/.."

system=${1:?mac, windows, linux or here}
python=$(command -v python3 || command -v python)
export CARGO_NET_RETRY=5

case "$system ${2:-}" in
    "mac --release")
        file=mac
        targets=(aarch64-apple-darwin x86_64-apple-darwin)
        # The oldest macOS the file starts on.
        export MACOSX_DEPLOYMENT_TARGET=11.0
        ;;
    "windows --release")
        file=windows.exe
        targets=(x86_64-pc-windows-msvc)
        ;;
    "linux --release")
        file=linux
        targets=(x86_64-unknown-linux-musl)
        if ! command -v musl-gcc >/dev/null; then
            sudo apt-get update -qq
            sudo apt-get install -y -qq musl-tools
        fi
        ;;
    "here ")
        file=here
        targets=("$(rustc -vV | sed -n 's/^host: //p')")
        ;;
    *)
        echo "build.sh: mac, windows or linux with --release, or here" >&2
        exit 2
        ;;
esac

# Which code this is. A build for this computer may be of files no commit has: it is not packed.
if [ "$file" != here ] || "$python" scripts/identity.py code --release >/dev/null 2>&1; then
    PENGUIN_CONNECTOR_CODE=$("$python" scripts/identity.py code --release)
    PENGUIN_CONNECTOR_BUILT=$("$python" scripts/identity.py built --release)
    export PENGUIN_CONNECTOR_CODE PENGUIN_CONNECTOR_BUILT
fi

if [ "$file" != here ]; then
    compiler=$(sed -n 's/^channel = "\(.*\)"/\1/p' rust-toolchain.toml)
    rustup toolchain install "$compiler" --profile minimal --no-self-update
    rustup target add --toolchain "$compiler" "${targets[@]}"
fi
cargo fetch --locked
scripts/test.sh

mkdir -p out
built=()
folder=$(cargo metadata --locked --offline --no-deps --format-version 1 |
    "$python" -c 'import json, sys; print(json.load(sys.stdin)["target_directory"], end="")')
for target in "${targets[@]}"; do
    # Without the feature `test-build`: the end of the wire is in no released file.
    cargo build -q --release --locked --offline --target "$target" --bin penguinslicer-connector
    built+=("$folder/$target/release/penguinslicer-connector")
done

sign() {
    # Nobody's name is on the files yet. A program for Apple's own processors does not start
    # without a signature, so a Mac file carries the one that names nobody.
    if [ "$file" = mac ]; then
        codesign --force --sign - "out/$file"
    fi
}

case "$file" in
    mac) lipo -create -output "out/$file" "${built[@]}" ;;
    windows.exe) cp "${built[0]}.exe" "out/$file" ;;
    *) cp "${built[0]}" "out/$file" ;;
esac
chmod 755 "out/$file"
sign

# The file starts and says the code it is built of, and has no part of the test build.
said=$("out/$file" version)
echo "$said"
if [ -n "${PENGUIN_CONNECTOR_CODE:-}" ]; then
    [[ "$said" == "penguinslicer-connector code $PENGUIN_CONNECTOR_CODE"* ]]
fi
if grep -aq "the harness went away without close" "out/$file"; then
    echo "build.sh: out/$file holds the test build's end of the wire" >&2
    exit 1
fi
