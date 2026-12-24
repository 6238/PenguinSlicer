.PHONY: install sync install-orca orca-source settings-table test test-parallel test-flakes coverage test-orca test-orca-locked catalog-calibration test-upstream upgrade-orca image image-check previous-release

UV ?= uv
PYTEST = $(UV) run --project $(CURDIR) pytest
include $(CURDIR)/../workers.mk
# The runs of test-flakes.
RUNS ?= 10

# The Python environment and Orca Slicer (slice/tools/orca, pinned in scripts/install-orca.sh).
install: sync install-orca

sync:
	$(UV) sync --project $(CURDIR)

install-orca:
	$(CURDIR)/scripts/install-orca.sh

# The pinned Orca's source (the three files the table of settings is read from), fetched and
# verified against SHA_SOURCE in scripts/install-orca.sh into slice/tools/orca-source.
orca-source:
	$(UV) run --project $(CURDIR) python $(CURDIR)/scripts/fetch_orca_source.py

# Regenerate src/penguin_slice/settings/table.json from that source and the profile catalog.
settings-table: orca-source
	$(UV) run --project $(CURDIR) python $(CURDIR)/scripts/make_settings_table.py

# The fast suite: no Orca, no network, no waiting. Random order on every run (rerun one order
# with `--randomly-seed=<seed>`). Quiet (-q), so a passing run stays under a hundred lines; the
# seed is printed here, since -q hides pytest-randomly's own header. On WORKERS processes
# (workers.mk).
test test-parallel:
	@seed=$$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); echo "random order: --randomly-seed=$$seed"; \
	$(PYTEST) -q -n $(WORKERS) $(SLOWEST) -p randomly --randomly-seed=$$seed $(CURDIR)/tests

.PHONY: test-late
test-late:
	@$(LATE) $(PYTEST) -q -n $(WORKERS) -p late_threads $(or $(TESTS),tests) || exit 1; done

# The fast suite RUNS times on WORKERS workers, each run in a new random order: the seed is
# drawn fresh from /dev/urandom and printed, so a failing order can be rerun with
# `--randomly-seed=<seed>`.
test-flakes:
	@run=1; while [ $$run -le $(RUNS) ]; do \
		seed=$$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); \
		echo "test-flakes: run $$run of $(RUNS), --randomly-seed=$$seed"; \
		$(PYTEST) -q -n $(WORKERS) -p no:cacheprovider --randomly-seed=$$seed $(CURDIR)/tests \
			|| { echo "test-flakes: FAILED with --randomly-seed=$$seed"; exit 1; }; \
		run=$$((run + 1)); \
	done

# Branch coverage of the package under the fast suite; fails under 100%.
coverage:
	cd $(CURDIR) && $(UV) run coverage erase
	cd $(CURDIR) && $(COVERED) $(PYTEST) -q $(COVER) -p no:randomly $(CURDIR)/tests
	cd $(CURDIR) && $(UV) run coverage combine -q
	cd $(CURDIR) && $(UV) run --project $(CURDIR) coverage report --rcfile=$(CURDIR)/pyproject.toml --fail-under=100

# The upstream check: the tests that run the real Orca Slicer, one at a time, each pinning
# one behaviour of the pinned Orca the slice service relies on. Install Orca first.
test-upstream: orca-source
	$(PYTEST) -v -p no:randomly --durations=0 $(CURDIR)/tests_orca

test-orca: test-upstream

# The real-Orca tests under the real-Orca lock every agent and person on this machine shares
# (the same path together/Makefile takes: one real Orca at a time), one test at a time, quiet.
# TESTS names a file or folder, relative to slice/ or absolute; the whole of tests_orca/ by
# default. pytest runs from the slice service's own environment, not through `uv run`, so the
# memory limit bounds pytest itself. No limit of time: a stuck test is ended by the plugin
# (test_support/slow_and_stuck.py). No dependency on orca-source or install-orca, which may reach the network: Orca and
# its source must already be in tools/.
ORCA_LOCK ?= /var/tmp/penguin-locks/real-orca.lock
ORCA_RUN_AS_BYTES ?= 4294967296
TESTS ?= tests_orca
test-orca-locked:
	mkdir -p $(dir $(ORCA_LOCK))
	cd $(CURDIR) && flock $(ORCA_LOCK) env MALLOC_ARENA_MAX=2 \
		prlimit --as=$(ORCA_RUN_AS_BYTES) -- $(CURDIR)/.venv/bin/python -m pytest -q -p no:randomly \
		-c $(CURDIR)/pyproject.toml --rootdir=$(CURDIR) $(TESTS)

# The one-off slice per printer type and nozzle (scripts/catalog_calibration.py): a calibration
# run of the catalog against the real Orca, never part of a suite, run by the agent who builds a
# catalog, under the same lock and memory limit as test-orca-locked, and ended after an hour. It writes its record under
# docs/orchestration/catalog/records/ (OUT names another file).
OUT ?=
ORCA_RUN_LIMIT_S ?= 3600
catalog-calibration:
	mkdir -p $(dir $(ORCA_LOCK))
	cd $(CURDIR) && flock $(ORCA_LOCK) env MALLOC_ARENA_MAX=2 timeout --kill-after=10 $(ORCA_RUN_LIMIT_S) \
		prlimit --as=$(ORCA_RUN_AS_BYTES) -- $(CURDIR)/.venv/bin/python $(CURDIR)/scripts/catalog_calibration.py \
		$(if $(OUT),--out $(OUT))

# The slice container's image, built as Railway builds it: the repository's root as the
# context, slice/Dockerfile as the file. PLATFORM=linux/amd64 builds Railway's architecture on
# another machine (docker buildx with QEMU); by default, this machine's.
IMAGE ?= penguin-slice:local
PLATFORM ?=
image:
	docker build $(if $(PLATFORM),--platform $(PLATFORM)) -f $(CURDIR)/Dockerfile -t $(IMAGE) $(CURDIR)/..

# The image's checks, with docker (not in the fast suite): it answers, Orca is confined to its
# scratch folder, the real Orca slices as its own user, it stops on SIGTERM
# (container/check-image.sh says what each shows). Without docker, the same checks run in the
# deployed slice container: `railway ssh ... -- /app/slice/container/check-container.sh`
# (README-details.md, "The slice container's checks").
image-check: image
	$(CURDIR)/container/check-image.sh $(IMAGE)

# The previous release's examples of the HTTP interface, which the fast suite holds the new
# slice service to (tests/test_previous_release.py): copied from contracts/examples/ in the
# change after an interface change has been deployed. The answers the front server reads, by
# name: not health.json, whose only caller is Railway's health check, which reads its status.
PREVIOUS_ANSWERS = part-record.json slice-accepted.json slices-list.json events.txt log.json file-deleted.json \
	no-user-key.json stopping.json
previous-release:
	cp $(addprefix $(CURDIR)/../contracts/examples/slice-http/,$(PREVIOUS_ANSWERS)) \
		$(CURDIR)/../contracts/examples/plate-configuration-phase-2.json \
		$(CURDIR)/../contracts/examples/error-report-parts-missing.json $(CURDIR)/tests/fixtures/previous-release/
	cp $(CURDIR)/../contracts/examples/parts/bracket.stl $(CURDIR)/../contracts/examples/parts/spacer.stl \
		$(CURDIR)/tests/fixtures/previous-release/parts/

# Move the Orca pin: fetch and verify VERSION, regenerate the profiles, run the upstream check.
upgrade-orca:
	@test -n "$(VERSION)" || { echo "usage: make upgrade-orca VERSION=x.y.z"; exit 2; }
	$(UV) run --project $(CURDIR) python $(CURDIR)/scripts/upgrade_orca.py $(VERSION)
