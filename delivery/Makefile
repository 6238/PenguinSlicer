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
#   make connector-tarball  the connector alone, as one archive, in dist/
#   make hardware-smoke  starts a REAL print on a REAL printer; see connector/tests/hardware_smoke.py
#   make printer-messages LOG=<folder> [CONNECTOR=<id>] [FROM=<time>] [TO=<time>]
#                        what the printer messages in a log folder hold, per connector and hour
#   make printer-messages-secret LOG=<folder> [SETTINGS=<the connector's settings folder>]
#                        exits 1 if the access code (PENGUIN_PRINTER_ACCESS_CODE, or else the
#                        settings' config.toml) is in any printer message; never prints it
#   make scenario-from-log LOG=<folder> CONNECTOR=<id> FROM=<time> TO=<time> OUT=<file>
#                        [SETTINGS=<the connector's settings folder>] [SERIAL=<the printer's serial>]
#                        a stretch of one connector's printer messages as a scenario of the
#                        simulated printer, serials, names and addresses replaced; read what
#                        it prints before the file is committed

.PHONY: install test test-parallel test-repeat slowest coverage test-properties test-sim \
        test-upstream upgrade-printer-library test-together together connector-tarball \
        hardware-smoke printer-messages printer-messages-secret scenario-from-log

UV := uv run --project $(CURDIR)
FAST := -m "not threads and not simulator and not properties"
REPEATS ?= 10

install:
	uv sync --project $(CURDIR)

test:
	$(UV) pytest -q $(FAST)

test-parallel:
	$(UV) pytest -q $(FAST) -n 2

test-repeat:
	@for run in $$(seq 1 $(REPEATS)); do \
		echo "== run $$run of $(REPEATS)"; \
		$(UV) pytest -q $(FAST) -p randomly || exit 1; \
	done

slowest:
	$(UV) pytest -q $(FAST) --durations=10 --durations-min=0

coverage:
	$(UV) coverage erase
	$(UV) coverage run -m pytest -q $(FAST) -p no:randomly
	$(UV) coverage report

# Three tests of 60 to 120 random sequences each, on two workers, in a few seconds. A
# failing sequence is reported as found, never shrunk, so a real bug fails the target
# within the per-test limit (30 s, pyproject.toml) plus one more run of that sequence.
test-properties:
	$(UV) pytest -q -m properties -n 2 -p no:randomly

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

# The connector alone, as one archive: unpack it, `pip install ./penguinslicer-connector`
# into a venv (its pyproject.toml carries the pins), then run it with
# `python -m penguin_delivery_connector`. Staged through a directory rather than tar's
# --transform, so it works with BSD tar as well as GNU tar.
CONNECTOR_TARBALL ?= dist/penguinslicer-connector.tar.gz
connector-tarball:
	@rm -rf dist/penguinslicer-connector
	@mkdir -p dist/penguinslicer-connector
	@cp -R connector/penguin_delivery_connector connector/pyproject.toml dist/penguinslicer-connector/
	@find dist/penguinslicer-connector -name __pycache__ -type d -prune -exec rm -rf {} +
	@tar -C dist -czf $(CONNECTOR_TARBALL) penguinslicer-connector
	@rm -rf dist/penguinslicer-connector
	@echo "wrote $(CONNECTOR_TARBALL)"

hardware-smoke:
	$(UV) python connector/tests/hardware_smoke.py

# The printer messages in a log folder (standard library only). LOG and SETTINGS are
# absolute paths, or relative to delivery/. The access code is never given on the command line.
printer-messages:
	@test -n "$(LOG)" || { echo "usage: make printer-messages LOG=<folder> [CONNECTOR=<id>] [FROM=<time>] [TO=<time>]"; exit 2; }
	$(UV) python scripts/printer_messages.py summary "$(LOG)" $(if $(CONNECTOR),--connector "$(CONNECTOR)") $(if $(FROM),--from "$(FROM)") $(if $(TO),--to "$(TO)")

printer-messages-secret:
	@test -n "$(LOG)" || { echo "usage: make printer-messages-secret LOG=<folder> [SETTINGS=<folder>]"; exit 2; }
	$(UV) python scripts/printer_messages.py secret "$(LOG)" $(if $(SETTINGS),--settings "$(SETTINGS)")

scenario-from-log:
	@test -n "$(LOG)" -a -n "$(CONNECTOR)" -a -n "$(FROM)" -a -n "$(TO)" -a -n "$(OUT)" || { echo "usage: make scenario-from-log LOG=<folder> CONNECTOR=<id> FROM=<time> TO=<time> OUT=<file> [SETTINGS=<folder>] [SERIAL=<serial>]"; exit 2; }
	$(UV) python scripts/printer_messages.py scenario "$(LOG)" --connector "$(CONNECTOR)" --from "$(FROM)" --to "$(TO)" --out "$(OUT)" $(if $(SETTINGS),--settings "$(SETTINGS)") $(if $(SERIAL),--serial "$(SERIAL)")
