.PHONY: install connector wizard-build check-tests test test-guard test-orca

UV ?= uv
# The real-Orca lock every agent and person on this machine shares: one real Orca at a time
# (CLAUDE.md, "One real Orca at a time").
ORCA_LOCK ?= /var/tmp/penguin-locks/real-orca.lock
# No limit of time on the run or on a test, whose result never depends on how fast the machine is:
# test_support/slow_and_stuck.py names a test over the target (pyproject.toml), and ends one in which
# nothing can move any more. The servers the tests start are processes of their own; each test
# stops its own, and the end of the run, however it ends, stops any left (joined/keeper.py).
RUN_MEMORY ?= 4G
PYTHON = $(CURDIR)/.venv/bin/python
ARENAS = env MALLOC_ARENA_MAX=2
# The limit on the address space is given to each server a test starts
# (`JOINED_SERVER_AS_BYTES`, joined/processes.py), not to pytest: Chromium reserves far more
# address space than it uses and cannot start under it. The real Orca run gives none, since the
# slice service sets Orca's own.
SERVER_LIMIT = JOINED_SERVER_AS_BYTES=$$(numfmt --from=iec $(RUN_MEMORY))
PYTEST_ARGS = -m pytest -c $(CURDIR)/pyproject.toml --rootdir=$(CURDIR)
PYTEST = $(ARENAS) env $(SERVER_LIMIT) $(PYTHON) $(PYTEST_ARGS)
# Playwright's Chromium, where the wizard's install puts it (wizard/Makefile, BROWSERS): the
# folder PLAYWRIGHT_BROWSERS_PATH names when it can be written, else ~/.cache/ms-playwright.
BROWSERS := $(shell d="$${PLAYWRIGHT_BROWSERS_PATH:-$$HOME/.cache/ms-playwright}"; \
	if [ -w "$$d" ] || { [ ! -e "$$d" ] && mkdir -p "$$d" 2>/dev/null; }; then echo "$$d"; \
	else echo "$$HOME/.cache/ms-playwright"; fi)
export PLAYWRIGHT_BROWSERS_PATH := $(BROWSERS)

# The suite's environment, the two servers' environments it starts them from, printer
# delivery's (the simulated printer), the wizard's build tools with Playwright's Chromium, and
# the libraries the printer connector is built from (which needs cargo). The real Orca (about 506 MB) is installed only by
# test-orca.
install:
	$(UV) sync --project $(CURDIR)
	$(MAKE) -C $(CURDIR)/../slice sync
	$(MAKE) -C $(CURDIR)/../front install
	$(MAKE) -C $(CURDIR)/../delivery install
	$(MAKE) -C $(CURDIR)/../wizard sync install-browser
	$(MAKE) -C $(CURDIR)/../delivery/connector-rust install

# The printer connector the suite runs, built for this machine and for this suite: as the files
# users get, but that it can be told to have no limit of real time, which the suite needs.
# CONNECTOR names another one built so (`make -C delivery/connector-rust for-joined`), and then
# nothing is built.
CONNECTOR ?=
CONNECTOR_BUILT = $(CURDIR)/../delivery/connector-rust/out/for-joined
export PENGUIN_TEST_PROGRAM := $(abspath $(or $(CONNECTOR),$(CONNECTOR_BUILT)))
connector:
	$(if $(CONNECTOR),@:,$(MAKE) -C $(CURDIR)/../delivery/connector-rust for-joined)

# The wizard's page files, wizard/dist/, which the browser tests' front server serves.
wizard-build:
	$(MAKE) -C $(CURDIR)/../wizard build

# The joined suite: the real slice service with the slice service's stand-in Orca and the
# real front server with the development identity, on ports the system chooses, shared by the
# tests that stop or restart neither and fresh for each test that does; the browser tests drive
# the wizard's build in Chromium over the same servers. One test at a time, in random order
# (pytest-randomly prints the seed; rerun one order with `--randomly-seed=<seed>`), the ten
# slowest printed at the end. TESTS names part of it, relative to together/
# (`make -C together test TESTS=tests/test_browser_printer.py`), under the same limits and
# with the same Chromium. Each word of TESTS must be `tests` or start with `tests/`, and none may
# hold `..`: an empty TESTS, or one that climbs out of tests/ (`tests/../tests_orca`), would let
# pytest collect tests_orca/ and run the real Orca without its lock, and an absolute path would
# be joined to together/ and name nothing; each is refused before the build.
TESTS ?= tests
TESTS_REFUSED = $(strip $(if $(strip $(TESTS)),$(filter-out tests tests/%,$(TESTS)) $(foreach w,$(TESTS),$(if $(findstring ..,$(w)),$(w))),(empty)))
check-tests:
	$(if $(TESTS_REFUSED),$(error TESTS must name tests or paths under tests/, relative to together/; refused: $(TESTS_REFUSED)))
	@:
test: check-tests test-guard wizard-build connector
	$(PYTEST) --durations=10 $(addprefix $(CURDIR)/,$(TESTS))

# The fast tests of the suite's own guards (tests_guard/), with no server and no build: this
# Makefile's TESTS guard, by dry runs of `make -n test`, and the keeper, which stops the servers
# of a run that is cut off; `test` runs them first.
test-guard:
	$(ARENAS) $(PYTHON) $(PYTEST_ARGS) -q $(CURDIR)/tests_guard

# The walks with the real Orca, under the real-Orca lock: one over HTTP, one in the browser to a
# download, one in the browser from pairing to a finished print on the simulated printer.
# Not part of `test`; it installs the pinned Orca first.
test-orca: wizard-build connector
	$(MAKE) -C $(CURDIR)/../slice install-orca
	mkdir -p $(dir $(ORCA_LOCK))
	flock $(ORCA_LOCK) $(ARENAS) $(PYTHON) $(PYTEST_ARGS) -v -p no:randomly $(CURDIR)/tests_orca
