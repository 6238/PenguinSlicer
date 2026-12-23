.PHONY: install test lint build

CARGO ?= cargo
FEATURES = --locked --offline --features test-build

# The libraries of the lock file, once; `test` and `lint` reach nothing.
install:
	cd $(CURDIR) && $(CARGO) fetch --locked

# The fast suite, in random order (scripts/test.sh); the time limit is a hang guard.
test:
	@timeout --kill-after=10 600 $(CURDIR)/scripts/test.sh $(SEED)

lint:
	cd $(CURDIR) && $(CARGO) fmt --check && $(CARGO) clippy $(FEATURES) --all-targets -- -D warnings

# This computer's file, in out/, built as the released ones are.
build:
	$(CURDIR)/scripts/build.sh here
