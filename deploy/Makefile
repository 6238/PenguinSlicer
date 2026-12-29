.PHONY: install test coverage release setup deploy check check-credentials r2-calibration walk \
	connector-debug camera-calibration \
	sentry-setup sentry-usage sentry-recent sentry-logs sentry-repeating runs requests \
	failures sentry-resolve sentry-test sentry-hosted-test sentry-workfolder-check \
	sentry-key-disable sentry-key-enable sentry-revoke-key sentry-calibration

UV ?= uv
PYTHON = $(CURDIR)/.venv/bin/python
# Every run of pytest bounded on pytest's own process (CLAUDE.md, "Bound anything that might
# hang"): a limit on its address space. No limit of time: test_support/slow_and_stuck.py ends a
# stuck test.
BOUNDED = prlimit --as=$$(numfmt --from=iec 2G) --
PYTEST = $(BOUNDED) $(PYTHON) -m pytest -c $(CURDIR)/pyproject.toml --rootdir=$(CURDIR)

# The commands' environment, with their test tools (the commands need only Python 3.12).
install:
	$(UV) sync --project $(CURDIR)

# The fast suite: stand-ins for Railway and Cloudflare, no network, random order.
test:
	@seed=$$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); echo "random order: --randomly-seed=$$seed"; \
	$(PYTEST) -p randomly --randomly-seed=$$seed $(CURDIR)/tests

coverage:
	$(BOUNDED) $(PYTHON) -m coverage run --rcfile=$(CURDIR)/pyproject.toml -m pytest -c $(CURDIR)/pyproject.toml --rootdir=$(CURDIR) $(CURDIR)/tests
	$(PYTHON) -m coverage report --rcfile=$(CURDIR)/pyproject.toml --fail-under=100

# The commands (docs/guides/hosting.md). `check` and `deploy` run the front server's deploy
# check, which needs `make -C front install` first.
setup:
	cd $(CURDIR) && python3 -m penguin_deploy setup $(ARGS)

# One pull request, from open to running and verified (penguin_deploy/release.py): the only way to
# release. PR=<number>; ARGS=--dry-run looks at everything and changes nothing.
release:
	@cd $(CURDIR) && python3 -m penguin_deploy release --pr "$(PR)" $(ARGS)

deploy:
	cd $(CURDIR) && python3 -m penguin_deploy deploy --commit $(COMMIT) $(ARGS)

check:
	cd $(CURDIR) && python3 -m penguin_deploy check

# The owner's R2 credentials tried on the two buckets (the setup command also runs it).
check-credentials:
	cd $(CURDIR) && python3 -m penguin_deploy check-credentials

# The R2 calibration run, an agent's: the front server's bucket tests against a throwaway
# bucket of its own, with keys derived from POPCORNPENGUINS_CLOUDFLARE_API_TOKEN.
r2-calibration:
	cd $(CURDIR) && python3 -m penguin_deploy r2-calibration

# The walk alone (penguin_deploy/walk.py): needs `make -C front install`.
walk:
	cd $(CURDIR) && python3 -m penguin_deploy walk

# Sentry (penguin_deploy/sentry*.py), outside every suite: each reads Sentry's interface with
# SENTRY_AUTH_TOKEN, and finds [sentry]'s org and host (empty in settings.toml) in SENTRY_ORG
# and SENTRY_HOST or in what the token names.
# Times are printed in Pacific time.
MIN ?= 60
HOURS ?= 24

# The project penguinslicer, its key and its mail workflow (ARGS=--new-key: a new key).
sentry-setup:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-setup $(ARGS)

# The billing month's errors: PenguinSlicer's, the organisation's other projects, the total.
sentry-usage:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-usage

sentry-recent:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-recent --minutes $(MIN)

sentry-logs:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-logs --minutes $(MIN) --query "$(QUERY)"

sentry-repeating:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-repeating --hours $(HOURS)

runs:
	cd $(CURDIR) && python3 -m penguin_deploy runs --hours $(HOURS)

requests:
	cd $(CURDIR) && python3 -m penguin_deploy requests --hours $(HOURS)

failures:
	cd $(CURDIR) && python3 -m penguin_deploy failures --hours $(HOURS)

sentry-resolve:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-resolve --issue $(ISSUE)

# The deploy command's test error and line, then every sender's read back (up to 300 s).
sentry-test:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-test --mark $(MARK)

# Each service's own sentry-test in its container, through `railway ssh` (an ssh-agent's key).
sentry-hosted-test:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-hosted-test --mark $(MARK)

# Whether the slice service's work folder survives a restart: it kills the slice service
# process once, while nothing slices.
sentry-workfolder-check:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-workfolder-check

# Stop every send at once (the senders count the refusals as drops), and undo it.
sentry-key-disable:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-key-disable

sentry-key-enable:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-key-enable

# Revoke an old client key, never the one stored at Railway (needs RAILWAY_API_TOKEN too).
sentry-revoke-key:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-revoke-key --key $(KEY)

# The calibration run's read-only calls, saved as shapes in tests/data/sentry/: an agent who
# did not record them reads every file before it is committed.
sentry-calibration:
	cd $(CURDIR) && python3 -m penguin_deploy sentry-calibration

# TEMPORARY, for the camera's calibration (deploy/README.md): with no ARGS the printer connectors
# in debug mode; with ARGS="--script <file> --out <folder>" a test script sent to one; and the
# camera's series, its pictures in OUT, a folder outside the checkout.
connector-debug:
	cd $(CURDIR) && python3 -m penguin_deploy connector-debug $(ARGS)

camera-calibration:
	cd $(CURDIR) && python3 -m penguin_deploy camera-calibration --out $(OUT) $(ARGS)
