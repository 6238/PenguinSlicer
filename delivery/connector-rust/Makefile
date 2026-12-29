.PHONY: install test lint build for-joined port-report

CARGO ?= cargo
FEATURES = --locked --offline --features test-build

# The libraries of the lock file, once; `test` and `lint` reach nothing.
install:
	cd $(CURDIR) && $(CARGO) fetch --locked

# The fast suite, in random order (scripts/test.sh). It has no limit of time: tests/run.py ends a test that is
# stuck.
test:
	@$(CURDIR)/scripts/test.sh $(SEED)

lint:
	cd $(CURDIR) && $(CARGO) fmt --check && $(CARGO) clippy $(FEATURES) --all-targets -- -D warnings

# What there is to follow of the Python connector, here or AT=<commit>. It fails nothing.
port-report:
	@python3 $(CURDIR)/scripts/port_report.py $(if $(AT),--at "$(AT)")

# The program for the joined suite, out/for-joined: compiled as the released ones are, with the feature
# `test-build`, so that the suite can take its limits of real time out (src/limits.rs).
for-joined:
	$(CURDIR)/scripts/for_joined.sh

# This computer's file, in out/, built as the released ones are.
build:
	$(CURDIR)/scripts/build.sh here
