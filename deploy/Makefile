.PHONY: install test coverage setup deploy check walk

UV ?= uv
PYTHON = $(CURDIR)/.venv/bin/python
# Every run of pytest bounded on pytest's own process (CLAUDE.md, "Bound anything that might
# hang"): a wall-clock limit and a limit on its address space.
BOUNDED = timeout --kill-after=10 120 prlimit --as=$$(numfmt --from=iec 2G) --
PYTEST = $(BOUNDED) $(PYTHON) -m pytest -c $(CURDIR)/pyproject.toml --rootdir=$(CURDIR)

# The commands' environment, with their test tools (the commands need only Python 3.12).
install:
	$(UV) sync --project $(CURDIR)

# The fast suite: stand-ins for Railway and Cloudflare, no network, random order.
test:
	$(PYTEST) $(CURDIR)/tests

coverage:
	$(BOUNDED) $(PYTHON) -m coverage run --rcfile=$(CURDIR)/pyproject.toml -m pytest -c $(CURDIR)/pyproject.toml --rootdir=$(CURDIR) $(CURDIR)/tests
	$(PYTHON) -m coverage report --rcfile=$(CURDIR)/pyproject.toml --fail-under=100

# The commands (docs/guides/hosting.md). `check` and `deploy` run the front server's deploy
# check, which needs `make -C front install` first.
setup:
	cd $(CURDIR) && python3 -m penguin_deploy setup $(ARGS)

deploy:
	cd $(CURDIR) && python3 -m penguin_deploy deploy --commit $(COMMIT) $(ARGS)

check:
	cd $(CURDIR) && python3 -m penguin_deploy check

# The walk alone (penguin_deploy/walk.py): needs `make -C front install`.
walk:
	cd $(CURDIR) && python3 -m penguin_deploy walk
