# How many processes a fast suite runs on (`make test`, `make test-parallel`), included by the
# Makefiles of front/, slice/ and delivery/. Half this machine's processors unless WORKERS says
# otherwise, so that a run leaves the other half to whatever else runs here; in a container,
# half of its own limit, which `nproc` need not know. WORKERS=0 runs in pytest's own process
# (for a debugger, or to see what a test prints as it runs).
WORKERS ?= $(shell n=$$(nproc); \
	if read quota period < /sys/fs/cgroup/cpu.max 2>/dev/null && [ "$$quota" != max ] \
		&& [ $$((quota / period)) -lt $$n ]; then n=$$((quota / period)); fi; \
	[ $$n -gt 1 ] && echo $$((n / 2)) || echo 1)
# What `make coverage` puts before pytest and gives it: the same processes, each measured
# (test_support/covered.py).
COVERED = COVERAGE_RC=$(CURDIR)/pyproject.toml PYTHONPATH=$(CURDIR)/../test_support
COVER = -p covered -n $(WORKERS)
# What every run says beside its count and its time: its five slowest tests, those of a second
# or more, so that a drift is seen as it starts. No test fails for its time.
SLOWEST = --durations=5 --durations-min=1
# `make test-late [TESTS=<files>]`: the fast suite, or the files named, three times over, each time
# with its threads late in another way (test_support/late_threads.py). For a new test that has
# threads or processes in it: it finds in a minute what a busy machine shows once a week.
LATE_TESTS = $(if $(filter command environment,$(firstword $(origin TESTS))),$(TESTS),tests)
LATE_FORMS ?= begin start handover
LATE = for form in $(LATE_FORMS); do echo "== late: $$form"; PENGUIN_LATE=$$form PYTHONPATH=$(CURDIR)/../test_support
