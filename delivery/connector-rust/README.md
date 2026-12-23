# The printer connector as one executable

This Rust project builds PenguinSlicer's printer connector as one file a person downloads and
starts, with nothing to install. [Its design](../../docs/specs/2026-12-22-rust-connector-design.md)
says why and what it is to be, and [its plan](../../docs/plans/2026-12-23-rust-connector-plan.md)
in which steps. It is not the printer connector anyone uses yet: that is still `connector.py`, from
[`../connector/`](../connector/).

**Built so far:** it starts, says which code it is, reads the settings, takes the lock that allows
one run in a folder, and brings itself up to date. Then it says that it cannot print yet and ends.
`pair` and `status` say that they are not built. The window of a program started by a double-click
closes when the program ends, so its last lines are not seen there; the port to come keeps it
open.

## Commands

| Command | What it does |
|---|---|
| `make install` | Fetches the libraries of `Cargo.lock` once. It is the only one of these that reaches the network, but for `make build` |
| `make test` | The fast suite, in random order, in about two seconds once built. `SEED=<n>` runs one order again |
| `make lint` | The formatter's and the linter's check, a warning being a fault |
| `make build` | This computer's file in `out/here`, built as the released files are |

The compiler's version is in `rust-toolchain.toml` and is taken by `rustup` when it is missing.
In a place several agents share, set `RUSTUP_HOME`, `CARGO_HOME` and `CARGO_TARGET_DIR` to folders
outside the home folder and the checkout, and `CARGO_BUILD_JOBS` to a small number.

## What the parts are

| File | What it holds |
|---|---|
| `src/commands.rs` | The commands and their options, and the order of a start |
| `src/version.rs` | The code id and the build time, in one stamp that the build puts into the file |
| `src/settings.rs` | Reading `config.toml` in every form the Python connector reads. It writes nothing yet |
| `src/run_lock.rs` | The lock on `run.lock`, the same one the Python connector takes |
| `src/update.rs`, `src/swap.rs` | The update: asking, downloading, checking and trying the new file, then putting it in the place of the one that runs |
| `src/interrupt.rs` | Ctrl-C before the connector runs |
| `src/wire.rs`, `src/bin/connector-test-build.rs` | The test build, which speaks the plan's [wire](../../docs/plans/2026-12-23-rust-connector-plan.md#the-wire) with the harness. It is behind the feature `test-build`, and no released file holds it |
| `scripts/build.sh`, `scripts/pack.py`, `scripts/identity.py` | One system's file, the joining of the three into a connector version, and which code a checkout is |
| `tests/` | The programs run whole against a server on loopback, on Python's standard library |

## Rules the code keeps

- **The update is the one part a later connector version cannot mend** in a program that is already
  on somebody's computer, with reading the settings and taking the lock, which come before it.
  They stay small, and a change to them needs a test of each way it can fail.
- **A failed update never stops the connector.** It says why in one line and goes on as it is.
- **One start makes at most one update.** The new program is started with
  `PENGUIN_CONNECTOR_FROM_UPDATE` set, and asks nothing.
- **These never change their form,** since programs already downloaded read them: the first line
  that `version` prints, `penguinslicer-connector code <code id>`; the answer of
  `/connector/current`; and the download addresses.
- **A file is never written over.** The old program is renamed aside, and removed at the start
  after.
- **The settings are read alike by both connectors.** `tests/fixtures/settings/` holds each form
  with the reading expected of it, and one test on each side holds its connector to them.
- **An interval is an option the help does not show,** as in the Python connector.

## Which code a file is of

The code id is the first twelve digits of git's hash of this folder at a commit:
`git rev-parse <commit>:delivery/connector-rust`. Any change in this folder, this page included,
gives a new one, and so a new connector version. The build time is the time of the last commit
on the first-parent line that changed the folder. Neither depends on the computer that builds.

[The build workflow](../../.github/workflows/connector.yml) calls `scripts/build.sh <system>
--release` on a computer of each system and then `scripts/pack.py`, for commits however old, so the
form of those two calls does not change. The files are signed with nobody's name;
`scripts/build.sh` has the place for it.

## Seen and believed

Every test above runs on Linux, and the build workflow runs them on Mac and Windows too. Until it
has run, what the code does there is believed: that Windows lets a running program be renamed and
not deleted, that `LockFile` on the first byte meets the lock Python takes with
`msvcrt.locking`, that a Mac keeps no quarantine on a file the connector downloaded itself, and
that a Mac or a virus scanner looks at a new program for less than the 30 seconds it is given. The
code for both systems passes the compiler's and the linter's checks on Linux.
