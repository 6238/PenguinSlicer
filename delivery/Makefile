# Printer delivery: the relay and the connector. Run from anywhere with `make -C delivery <target>`.
#
#   make test            the fast suite: no socket, no wall clock, random order. It builds the
#                        connector's test build first, and the tests run that
#   make test-parallel   the fast suite on two workers (the machine's cap for parallel tests)
#   make test-repeat     the fast suite ten times in a row, each in a new random order
#   make slowest         the fast suite with its ten slowest tests listed
#   make coverage        branch coverage per module under the fast suite
#   make test-properties the random sequences (Hypothesis), before a commit and by reviewers
#   make printer-messages LOG=<folder> [CONNECTOR=<id>] [FROM=<time>] [TO=<time>]
#                        what the printer messages in a log folder hold, per connector and hour
#   make scenario-from-log LOG=<folder> CONNECTOR=<id> FROM=<time> TO=<time> OUT=<file>
#                        [SERIAL=<the printer's serial>, replaced besides the one found]
#                        a stretch of one connector's printer messages as a scenario of the
#                        simulated printer, serials, names, ids and addresses replaced by
#                        their place; read what it prints before the file is committed
#   make fault-tables    takes the printers' fault tables from Orca's repository at the tag
#                        in relay/pyproject.toml (orca-fault-tables) over HTTPS; commit them
#   make released-connector COMMIT=3717e64c   (and COMMIT=4be4975b)
#                        two printer connectors as released, once in a checkout: built from
#                        git for tests/test_released_rust_connector.py, kept in .released/

.PHONY: install test test-parallel test-repeat slowest coverage test-properties \
        connector printer-messages scenario-from-log fault-tables released-connector

# The printer connector as released, for tests/test_released_rust_connector.py: the test build
# of delivery/connector-rust/ at COMMIT, kept outside git in .released/<COMMIT>/.
released-connector:
	@test -n "$(COMMIT)" || { echo "usage: make released-connector COMMIT=<commit>"; exit 2; }
	git -C $(CURDIR) cat-file -e "$(COMMIT)^{commit}"
	@set -e; scratch=$$(mktemp -d); trap 'rm -rf "$${scratch:?}"' EXIT; \
	git -C $(CURDIR)/.. archive "$(COMMIT)" -- delivery | tar -x -C "$$scratch"; \
	cd "$$scratch/delivery/connector-rust"; \
	$(CARGO) fetch --locked; \
	CARGO_TARGET_DIR="$$scratch/target" $(CARGO) build -q --locked --offline --features test-build \
		--bin connector-test-build; \
	mkdir -p "$(CURDIR)/.released/$(COMMIT)"; echo '*' > "$(CURDIR)/.released/.gitignore"; \
	cp "$$scratch/target/debug/connector-test-build" "$(CURDIR)/.released/$(COMMIT)/"

# The connector the tests run (tests/harness/): its test build, from this checkout.
CARGO ?= cargo
CARGO_TARGET_DIR ?= $(CURDIR)/connector-rust/target
export CARGO_TARGET_DIR
export PENGUIN_TEST_CONNECTOR = $(CARGO_TARGET_DIR)/debug/connector-test-build
connector:
	@cd $(CURDIR)/connector-rust && $(CARGO) build -q --locked --offline --features test-build \
		--bin connector-test-build

UV := uv run --project $(CURDIR)
FAST := -m "not properties"
REPEATS ?= 10
include $(CURDIR)/../workers.mk

install:
	uv sync --project $(CURDIR)
	cd $(CURDIR)/connector-rust && $(CARGO) fetch --locked

# Random order; -q hides pytest-randomly's own header, so the seed is drawn and printed here
# (rerun one order with `--randomly-seed=<seed>`). On WORKERS processes (workers.mk).
test test-parallel: connector
	@seed=$$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); echo "random order: --randomly-seed=$$seed"; \
	$(UV) pytest -q $(FAST) -n $(WORKERS) $(SLOWEST) -p randomly --randomly-seed=$$seed

test-late: connector
	@$(LATE) $(UV) pytest -q $(FAST) -n $(WORKERS) -p late_threads $(TESTS) || exit 1; done

test-repeat: connector
	@for run in $$(seq 1 $(REPEATS)); do \
		echo "== run $$run of $(REPEATS)"; \
		$(UV) pytest -q $(FAST) -n $(WORKERS) -p randomly || exit 1; \
	done

slowest: connector
	$(UV) pytest -q $(FAST) --durations=10 --durations-min=0

coverage: connector
	$(UV) coverage erase
	$(COVERED) $(UV) pytest -q $(FAST) $(COVER) -p no:randomly
	$(UV) coverage combine -q
	$(UV) coverage report

# Three tests of 60 to 120 random sequences each, a worker for each (README-details.md, "The
# property tests", says how long they take). A failing sequence is reported as found, never
# shrunk, so a real bug fails the target soon after it is found. No limit of time.
test-properties: connector
	$(UV) pytest -q -m properties -n 3 -p no:randomly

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
