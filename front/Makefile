.PHONY: install test test-parallel coverage onshape-calibration test-r2 test-hosted log image \
	image-check image-check-local measure-hosted profile-to-default

UV ?= uv
include $(CURDIR)/../workers.mk
# Every run of pytest is bounded on pytest's own process, never on a wrapper such as
# `uv run`: a limit on its address space, so a test looping on a fake clock fails instead of
# growing to gigabytes. No limit of time: test_support/slow_and_stuck.py ends a stuck test.
RUN_MEMORY ?= 4G
PYTHON = $(CURDIR)/.venv/bin/python
# glibc reserves 64 MB of address space for each thread's own malloc arena, up to eight per
# processor, which the limit on the address space counts: the test of forty progress
# streams holds about seventy threads, and with an arena each the run passes 4G and fails
# to start threads. Two arenas bound it; the memory used is unchanged.
BOUNDED = MALLOC_ARENA_MAX=2 prlimit --as=$$(numfmt --from=iec $(RUN_MEMORY)) --
PYTEST = $(BOUNDED) $(PYTHON) -m pytest -c $(CURDIR)/pyproject.toml --rootdir=$(CURDIR)

# The front server's Python environment, with its test tools.
# The render check of the fast suite runs in docs/user's environment (tests/test_docs_check.py),
# so that one is made too.
install:
	$(UV) sync --project $(CURDIR)
	$(MAKE) --no-print-directory -C $(CURDIR)/../docs/user install

.PHONY: docs-environment
docs-environment:
	@test -x $(CURDIR)/../docs/user/.venv/bin/python || { \
	  echo "docs/user has no environment, which the render check needs: run make -C front install" >&2; exit 1; }

# The fast suite: no real Orca, no network beyond loopback, no waiting, no fixed ports.
# Random order on every run (pytest-randomly prints the seed; rerun one order with
# `--randomly-seed=<seed>`).
# Quiet (-q), so a passing run stays under a hundred lines; the seed is printed here, since -q
# hides pytest-randomly's own header. On WORKERS processes (workers.mk).
test test-parallel: docs-environment
	@seed=$$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); echo "random order: --randomly-seed=$$seed"; \
	$(PYTEST) -q -n $(WORKERS) $(SLOWEST) -p randomly --randomly-seed=$$seed $(CURDIR)/tests

.PHONY: test-late
test-late: docs-environment
	@$(LATE) $(PYTEST) -q -n $(WORKERS) -p late_threads $(or $(TESTS),tests) || exit 1; done

# The calibration run of the stand-in for Onshape, outside every suite, run by hand once the
# PenguinSlicer Onshape app exists: its client identifier filled in deploy/settings.toml and
# its secret in PENGUINSLICER_ONSHAPE_CLIENT_SECRET. Serves at http://localhost:6238 (the only
# development address registered with the app; it stops, saying so, when the port is taken,
# as it is while the owner's running copy or PenguinCAM's development server runs) until one
# real sign-in comes back, then writes the record of its shapes (README-details.md, "The
# calibration run").
CALIBRATION_HOST ?= 0.0.0.0
onshape-calibration:
	$(PYTHON) -m penguin_front onshape-calibration --host $(CALIBRATION_HOST)

# Branch coverage of the package under the fast suite.
coverage:
	cd $(CURDIR) && $(PYTHON) -m coverage erase
	cd $(CURDIR) && $(COVERED) $(PYTEST) -q $(COVER) -p no:randomly $(CURDIR)/tests
	cd $(CURDIR) && $(PYTHON) -m coverage combine -q
	cd $(CURDIR) && $(PYTHON) -m coverage report --rcfile=$(CURDIR)/pyproject.toml --fail-under=100

# Outside every suite, run by hand. Each reaches a real service or runs real processes.

# The calibration run of the fake of R2: the bucket interface's tests against a real, empty,
# throwaway R2 bucket (PENGUIN_R2_ENDPOINT, PENGUIN_R2_ACCESS_KEY_ID,
# PENGUIN_R2_SECRET_ACCESS_KEY, PENGUIN_R2_CALIBRATION_BUCKET), deleting what it wrote.
test-r2:
	$(PYTEST) -q -p no:randomly $(CURDIR)/calibration

# The check after each deploy: URL=<the service's address> EXPECT=<the front service's commit
# or version> EXPECT_SLICE=<the slice service's commit or version>; asks only what needs no
# sign-in, the report of the joints among it, and holds no credential. Exits 1 with a plain
# report when not healthy, 2 for an argument refused.
test-hosted:
	$(PYTHON) -m penguin_front check-deploy --url "$(URL)" --expect "$(EXPECT)" \
		--expect-slice "$(EXPECT_SLICE)"

# The command that reads the log bucket: ARGS="--report slicing --since 7d", or raw lines by
# ARGS="--event error --code front.unexpected" or "--incident <id>", and the rest of
# `python -m penguin_front log --help`.
log:
	$(PYTHON) -m penguin_front log $(ARGS)

# The copy command, outside every suite: a profile an Onshape group made, copied into the
# built-in default and its contract example, ARGS="--group <id> --filament <name> --profile
# <name>" (and --state-dir <folder> or the R2 settings; --slice-url <address>). Read the
# profile's name and purpose first: a user typed them.
profile-to-default:
	$(PYTHON) -m penguin_front profile-to-default $(ARGS)

# The front server's image, built as Railway builds it: the repository's root as its context.
IMAGE ?= penguin-front:local
ROOT = $(abspath $(CURDIR)/..)
image:
	docker build -f $(CURDIR)/Dockerfile --build-arg PENGUIN_RELEASE_COMMIT=$$(git -C $(ROOT) rev-parse HEAD) -t $(IMAGE) $(ROOT)

# The image started with made-up settings against the fake of R2 and the stand-in slice
# service: its health route, the wizard's page and a file, its user, process 1, its stop.
image-check:
	$(PYTHON) $(CURDIR)/scripts/image_check.py --image $(IMAGE)

# The same checks of the image's own start command, run from the checkout, where docker
# cannot run.
image-check-local:
	$(PYTHON) $(CURDIR)/scripts/image_check.py --local

# The measurements only the hosted service can make: ARGS="upload --url ... --group ..."
# (scripts/measure_hosted.py says each).
measure-hosted:
	$(PYTHON) $(CURDIR)/scripts/measure_hosted.py $(ARGS)
