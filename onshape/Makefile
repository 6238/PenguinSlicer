.PHONY: test test-page check-node contracts

# The Onshape integration's browser half is plain JavaScript with no npm package: its suite runs
# on Node's own test runner, as the wizard's does (wizard/Makefile), and needs Node 24 or later.
NODE ?= node
ROOT := $(abspath $(CURDIR)/..)
# No limit of time on a test: one whose promise nothing can settle any more is ended by
# scripts/stuck.mjs, and one that loops for ever by this limit on its file's processor time, which a
# busy machine does not bring nearer. A test over 5 s is named and passes (quiet-reporter.mjs).
NODE_PROCESSOR_S ?= 300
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
	prlimit --cpu=$(NODE_PROCESSOR_S) $(NODE) --import $(CURDIR)/scripts/stuck.mjs --test --test-randomize --test-reporter=$(NODE_TEST_REPORTER) $(NODE_TEST_FLAGS) '$(CURDIR)/tests/**/*.test.js'

contracts:
	@python3 $(ROOT)/contracts/scripts/check_user_words.py
	@python3 $(ROOT)/contracts/scripts/check_to_be_built.py
	@python3 $(ROOT)/contracts/scripts/check_no_old_name.py
	@python3 $(ROOT)/contracts/scripts/make_nesting_plates.py --check
	@python3 $(ROOT)/contracts/scripts/make_settings_bounds.py --check
