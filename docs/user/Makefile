.PHONY: install test render render-check stub-pictures export

UV ?= uv
PYTHON = $(CURDIR)/.venv/bin/python
# Every run of pytest bounded on pytest's own process (CLAUDE.md, "Bound anything that might
# hang"): a limit on its address space. No limit of time: test_support/slow_and_stuck.py ends a
# stuck test.
BOUNDED = prlimit --as=$$(numfmt --from=iec 2G) --
PYTEST = $(BOUNDED) $(PYTHON) -m pytest -c $(CURDIR)/pyproject.toml --rootdir=$(CURDIR)

# The renderer's environment: the test tools from uv.lock, in an environment that sees the
# system Python's packages, where markdown-it-py and mdit-py-plugins are; the renderer then
# checks it has the pinned versions of both (render.py, PINNED).
SYSTEM_PYTHON ?= /usr/bin/python3
install:
	$(UV) venv --quiet --system-site-packages --allow-existing --python $(SYSTEM_PYTHON) $(CURDIR)/.venv
	$(UV) sync --quiet --project $(CURDIR)
	$(PYTHON) $(CURDIR)/render.py --versions

# The renderer's and the export's tests, in random order (the seed printed, since -q hides it).
test:
	@seed=$$(od -An -N4 -tu4 /dev/urandom | tr -d ' '); echo "random order: --randomly-seed=$$seed"; \
	$(PYTEST) -p randomly --randomly-seed=$$seed $(CURDIR)/tests

# Every documentation source into the documentation pages, docs.css and the help texts' module.
render:
	$(PYTHON) $(CURDIR)/render.py

# Renders into memory and exits 1 naming each output that differs from the committed one.
render-check:
	$(PYTHON) $(CURDIR)/render.py --check

# A grey picture for each name of pictures.json that has no file yet (the stubs).
stub-pictures:
	$(PYTHON) $(CURDIR)/render.py --stub-pictures

# The rendered documentation as plain files in OUT, an empty folder (export.py).
export:
	@test -f $(CURDIR)/export.py || { echo "export: docs/user/export.py is not built yet; the unit serving writes it"; exit 1; }
	$(PYTHON) $(CURDIR)/export.py --out "$(OUT)"
