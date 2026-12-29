# Printer delivery: the relay and the connector. Run from anywhere with `make -C delivery <target>`.
#
#   make test            the fast suite: no socket, no wall clock, random order
#   make test-parallel   the fast suite on two workers (the machine's cap for parallel tests)
#   make test-repeat     the fast suite ten times in a row, each in a new random order
#   make slowest         the fast suite with its ten slowest tests listed
#   make coverage        branch coverage per module under the fast suite
#   make test-properties the random sequences (Hypothesis), before a commit and by reviewers
#   make test-sim       the connector against the simulated printer, over loopback sockets
#   make test-upstream   the upstream check: the installed printer library, and test-sim
#   make upgrade-printer-library VERSION=x.y.z   move the one pin, re-lock, run the check
#   make test-together   the together run on real threads and a fake clock (in-process and
#                        over loopback)
#   make together        the together run, printing every state change
#   make test-uv         connector.py with the installed uv: fetched, changed, and with the
#                        server not answering (loopback only; the only check of how this uv
#                        keeps a script's environment)
#   make hardware-smoke  starts a REAL print on a REAL printer; see connector/tests/hardware_smoke.py
#   make printer-messages LOG=<folder> [CONNECTOR=<id>] [FROM=<time>] [TO=<time>]
#                        what the printer messages in a log folder hold, per connector and hour
#   make scenario-from-log LOG=<folder> CONNECTOR=<id> FROM=<time> TO=<time> OUT=<file>
#                        [SERIAL=<the printer's serial>, replaced besides the one found]
#                        a stretch of one connector's printer messages as a scenario of the
#                        simulated printer, serials, names, ids and addresses replaced by
#                        their place; read what it prints before the file is committed
#   make fault-tables    takes the printers' fault tables from Orca's repository at the tag
#                        in relay/pyproject.toml (orca-fault-tables) over HTTPS; commit them
#   make previous-connector COMMIT=<commit>
#                        the printer connector's package as it was at that commit, copied
#                        from git (never the working tree) into tests/previous_connector/ as
#                        test data, importable as `previous_connector`; commit what it writes
#   make released-connector COMMIT=3717e64c   (and COMMIT=4be4975b)
#                        the two Rust printer connectors as released, once in a checkout: built from
#                        git for tests/test_released_rust_connector.py, kept in .released/

.PHONY: install test test-parallel test-repeat slowest coverage test-properties test-sim \
        test-upstream upgrade-printer-library test-together together test-uv \
        hardware-smoke printer-messages scenario-from-log \
        fault-tables previous-connector released-connector

# The printer connector as released, for the test of it against a newer relay: the package at
# COMMIT, taken with `git archive`, its own absolute imports turned from
# `penguin_delivery_connector` to `previous_connector` (the only change made to it), so that it
# imports beside the current package. Its COMMIT file names where it came from.
PREVIOUS := $(CURDIR)/tests/previous_connector
previous-connector:
	@test -n "$(COMMIT)" || { echo "usage: make previous-connector COMMIT=<commit>"; exit 2; }
	git -C $(CURDIR) cat-file -e "$(COMMIT)^{commit}"
	rm -rf $(PREVIOUS)
	mkdir -p $(PREVIOUS)
	git -C $(CURDIR)/.. archive "$(COMMIT)" -- delivery/connector/penguin_delivery_connector \
		| tar -x -C $(PREVIOUS) --strip-components=3
	find $(PREVIOUS) -name '*.py' -exec sed -i 's/\bpenguin_delivery_connector\b/previous_connector/g' {} +
	git -C $(CURDIR) rev-parse "$(COMMIT)^{commit}" > $(PREVIOUS)/COMMIT

# The Rust printer connector as released, for tests/test_released_rust_connector.py: the test build
# of delivery/connector-rust/ at COMMIT, kept outside git in .released/<COMMIT>/.
CARGO ?= cargo
released-connector:
	@test -n "$(COMMIT)" || { echo "usage: make released-connector COMMIT=<commit>"; exit 2; }
	git -C $(CURDIR) cat-file -e "$(COMMIT)^{commit}"
	@set -e; scratch=$$(mktemp -d); trap 'rm -rf "$${scratch:?}"' EXIT; \
	git -C $(CURDIR)/.. archive "$(COMMIT)" -- delivery/connector-rust \
		delivery/connector/tests/fixtures | tar -x -C "$$scratch"; \
	cd "$$scratch/delivery/connector-rust"; \
	$(CARGO) fetch --locked; \
	CARGO_TARGET_DIR="$$scratch/target" $(CARGO) build -q --locked --offline --features test-build \
		--bin connector-test-build; \
	mkdir -p "$(CURDIR)/.released/$(COMMIT)"; echo '*' > "$(CURDIR)/.released/.gitignore"; \
	cp "$$scratch/target/debug/connector-test-build" "$(CURDIR)/.released/$(COMMIT)/"

UV := uv run --project $(CURDIR)
FAST := -m "not threads and not simulator and not properties and not uv"
REPEATS ?= 10
include $(CURDIR)/../workers.mk

install:
	uv sync --project $(CURDIR)

# Random order; -q hides pytest-randomly's own header, so the seed is drawn and printed here
# (rerun one order with `--randomly-seed=<seed>`). On WORKERS processes (workers.mk).
test test-parallel:
	@seed=$$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); echo "random order: --randomly-seed=$$seed"; \
	$(UV) pytest -q $(FAST) -n $(WORKERS) $(SLOWEST) -p randomly --randomly-seed=$$seed

# The simulator's tests too, which run real threads.
test-late:
	@$(LATE) $(UV) pytest -q -m "not threads and not properties and not uv" -n $(WORKERS) -p late_threads $(TESTS) || exit 1; done

test-repeat:
	@for run in $$(seq 1 $(REPEATS)); do \
		echo "== run $$run of $(REPEATS)"; \
		$(UV) pytest -q $(FAST) -n $(WORKERS) -p randomly || exit 1; \
	done

slowest:
	$(UV) pytest -q $(FAST) --durations=10 --durations-min=0

coverage:
	$(UV) coverage erase
	$(COVERED) $(UV) pytest -q $(FAST) $(COVER) -p no:randomly
	$(UV) coverage combine -q
	$(UV) coverage report

# Three tests of 60 to 120 random sequences each, a worker for each (README-details.md, "The
# property tests", says how long they take). A failing sequence is reported as found, never
# shrunk, so a real bug fails the target soon after it is found. No limit of time.
test-properties:
	$(UV) pytest -q -m properties -n 3 -p no:randomly

# One worker: each test starts its own simulated printer on ports the system picks.
test-sim:
	$(UV) pytest -q -m simulator -p no:randomly

test-upstream:
	$(UV) pytest -q -m "upstream or simulator" -p no:randomly

upgrade-printer-library:
	@test -n "$(VERSION)" || { echo "usage: make upgrade-printer-library VERSION=x.y.z"; exit 2; }
	$(UV) python scripts/upgrade_printer_library.py $(VERSION)

test-together:
	$(UV) pytest -q -m threads

together:
	$(UV) python -m together $(ARGS)

# One worker: each test runs the real uv several times, with its own cache and loopback
# server on a port the system picks.
test-uv:
	$(UV) pytest -q -m uv -p no:randomly

hardware-smoke:
	$(UV) python connector/tests/hardware_smoke.py

# The printer messages in a log folder (standard library only). LOG and OUT are absolute
# paths, or relative to delivery/. Neither needs the access code: the connector replaces it.
printer-messages:
	@test -n "$(LOG)" || { echo "usage: make printer-messages LOG=<folder> [CONNECTOR=<id>] [FROM=<time>] [TO=<time>]"; exit 2; }
	$(UV) python scripts/printer_messages.py summary "$(LOG)" $(if $(CONNECTOR),--connector "$(CONNECTOR)") $(if $(FROM),--from "$(FROM)") $(if $(TO),--to "$(TO)")

fault-tables:
	$(UV) python scripts/take_fault_tables.py

scenario-from-log:
	@test -n "$(LOG)" -a -n "$(CONNECTOR)" -a -n "$(FROM)" -a -n "$(TO)" -a -n "$(OUT)" || { echo "usage: make scenario-from-log LOG=<folder> CONNECTOR=<id> FROM=<time> TO=<time> OUT=<file> [SERIAL=<serial>]"; exit 2; }
	$(UV) python scripts/printer_messages.py scenario "$(LOG)" --connector "$(CONNECTOR)" --from "$(FROM)" --to "$(TO)" --out "$(OUT)" $(if $(SERIAL),--serial "$(SERIAL)")
