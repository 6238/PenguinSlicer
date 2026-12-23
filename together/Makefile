.PHONY: install connector-dependencies wizard-build check-tests test test-guard test-orca

UV ?= uv
# The real-Orca lock every agent and person on this machine shares: one real Orca at a time
# (CLAUDE.md, "One real Orca at a time").
ORCA_LOCK ?= /var/tmp/penguin-locks/real-orca.lock
# Every run of pytest is bounded on pytest's own process, never on a wrapper such as `uv run`,
# which a timeout would kill while leaving pytest running: a wall-clock limit for the whole run
# and a limit on its address space. The servers the tests start are processes of their own,
# outside this limit; each test stops its own, and pytest's own end stops any left.
# Both limits are hang guards, never a check of speed. The run is nineteen tests that wait on no
# real interval (README.md, "No real waits"); it prints its ten slowest and names each test over
# the target in tests/conftest.py (TEST_TARGET_S) as a finding, not a failure. Its figures are in
# README.md.
RUN_LIMIT_S ?= 600
RUN_MEMORY ?= 4G
PYTHON = $(CURDIR)/.venv/bin/python
TIMED = env MALLOC_ARENA_MAX=2 timeout --kill-after=10 $(RUN_LIMIT_S)
# The limit on the address space is given to each server a test starts
# (`JOINED_SERVER_AS_BYTES`, joined/processes.py), not to pytest: Chromium reserves far more
# address space than it uses and cannot start under it. The real Orca run gives none, since the
# slice service sets Orca's own.
SERVER_LIMIT = JOINED_SERVER_AS_BYTES=$$(numfmt --from=iec $(RUN_MEMORY))
PYTEST_ARGS = -m pytest -c $(CURDIR)/pyproject.toml --rootdir=$(CURDIR)
PYTEST = $(TIMED) env $(SERVER_LIMIT) $(PYTHON) $(PYTEST_ARGS)
# Playwright's Chromium, where the wizard's install puts it (wizard/Makefile, BROWSERS): the
# folder PLAYWRIGHT_BROWSERS_PATH names when it can be written, else ~/.cache/ms-playwright.
BROWSERS := $(shell d="$${PLAYWRIGHT_BROWSERS_PATH:-$$HOME/.cache/ms-playwright}"; \
	if [ -w "$$d" ] || { [ ! -e "$$d" ] && mkdir -p "$$d" 2>/dev/null; }; then echo "$$d"; \
	else echo "$$HOME/.cache/ms-playwright"; fi)
export PLAYWRIGHT_BROWSERS_PATH := $(BROWSERS)

# The suite's environment, the two servers' environments it starts them from, printer
# delivery's (the connector and the simulated printer), and the wizard's build tools with
# Playwright's Chromium. The real Orca (about 506 MB) is installed only by
# test-orca.
install:
	$(UV) sync --project $(CURDIR)
	$(MAKE) -C $(CURDIR)/../slice sync
	$(MAKE) -C $(CURDIR)/../front install
	$(MAKE) -C $(CURDIR)/../delivery install
	$(MAKE) -C $(CURDIR)/../wizard sync install-browser
	$(MAKE) -C $(CURDIR) connector-dependencies

# The wheels of the printer connector's pinned dependencies and of theirs, for the one joined
# test that runs a downloaded `connector.py` with this machine's `uv`
# (tests/test_connector_file.py): written into .connector-wheels/ for the suite's own
# interpreter, from the pins in delivery/connector/pyproject.toml. This step reaches the
# package index, as every install does; the test then gives `uv` this folder in place of the
# index and reaches nothing but loopback. Run it again when a pin changes.
CONNECTOR_WHEELS = $(CURDIR)/.connector-wheels
connector-dependencies:
	mkdir -p $(CONNECTOR_WHEELS)
	$(PYTHON) -c "import sys, tomllib; print('\n'.join(tomllib.load(open(sys.argv[1], 'rb'))['project']['dependencies']))" $(CURDIR)/../delivery/connector/pyproject.toml > $(CONNECTOR_WHEELS)/pins.txt
	$(UV) run --quiet --no-project --with pip --python $(PYTHON) python -m pip wheel --quiet --disable-pip-version-check -w $(CONNECTOR_WHEELS) -r $(CONNECTOR_WHEELS)/pins.txt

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
#
# CONNECTOR names the Rust connector's executable, built for this machine
# (`make -C delivery/connector-rust build` writes out/here): every test that uses a printer
# connector then uses that one, and tests/test_connector_executable.py runs too. Without it they
# use the Python connector.
CONNECTOR ?=
export PENGUIN_TEST_PROGRAM := $(abspath $(CONNECTOR))
TESTS ?= tests
TESTS_REFUSED = $(strip $(if $(strip $(TESTS)),$(filter-out tests tests/%,$(TESTS)) $(foreach w,$(TESTS),$(if $(findstring ..,$(w)),$(w))),(empty)))
check-tests:
	$(if $(TESTS_REFUSED),$(error TESTS must name tests or paths under tests/, relative to together/; refused: $(TESTS_REFUSED)))
	@:
test: check-tests test-guard wizard-build
	$(PYTEST) --durations=10 $(addprefix $(CURDIR)/,$(TESTS))

# The fast tests of this Makefile's TESTS guard (tests_guard/): dry runs of `make -n test`,
# with no server and no build, ten cases in under a second; `test` runs them first.
test-guard:
	$(TIMED) $(PYTHON) $(PYTEST_ARGS) -q $(CURDIR)/tests_guard

# The walks with the real Orca, under the real-Orca lock: one over HTTP, one in the browser to a
# download, one in the browser from pairing to a finished print on the simulated printer.
# Not part of `test`; it installs the pinned Orca first.
test-orca: wizard-build
	$(MAKE) -C $(CURDIR)/../slice install-orca
	mkdir -p $(dir $(ORCA_LOCK))
	flock $(ORCA_LOCK) $(TIMED) $(PYTHON) $(PYTEST_ARGS) -v -p no:randomly $(CURDIR)/tests_orca
