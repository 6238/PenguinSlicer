.PHONY: test test-page check-node contracts

# The Onshape integration's browser half is plain JavaScript with no npm package: its suite runs
# on Node's own test runner, as the wizard's does (wizard/Makefile), and needs Node 24 or later.
NODE ?= node
ROOT := $(abspath $(CURDIR)/..)
# A bound on each test, so that a test that hangs fails instead of holding the suite.
NODE_TEST_TIMEOUT_MS ?= 60000
NODE_TEST_FLAGS ?=
# A passing run prints Node's summary only (scripts/quiet-reporter.mjs); NODE_TEST_REPORTER=spec
# prints a line for every test.
NODE_TEST_REPORTER ?= $(CURDIR)/scripts/quiet-reporter.mjs

# The fast suite: the browser half's tests in a random order (Node prints the seed), then the
# contracts' five check scripts, each quiet when it passes.
test: check-node test-page contracts

check-node:
	@python3 $(CURDIR)/scripts/check_node.py $(NODE)

test-page:
	$(NODE) --test --test-randomize --test-reporter=$(NODE_TEST_REPORTER) --test-timeout=$(NODE_TEST_TIMEOUT_MS) $(NODE_TEST_FLAGS) '$(CURDIR)/tests/**/*.test.js'

contracts:
	@python3 $(ROOT)/contracts/scripts/check_user_words.py
	@python3 $(ROOT)/contracts/scripts/check_to_be_built.py
	@python3 $(ROOT)/contracts/scripts/check_no_old_name.py
	@python3 $(ROOT)/contracts/scripts/make_nesting_plates.py --check
	@python3 $(ROOT)/contracts/scripts/make_settings_bounds.py --check
