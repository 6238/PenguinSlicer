.PHONY: install check-node sync install-browser test test-page test-tools test-browser build look look-parts look-parts-step look-configuration \
	look-layout-step measure-layout look-settings-step look-preview-step look-result-send look-printer look-pairing-send look-print-card look-send-step look-final-fixes look-panel-feedback look-panel-2 look-invalidation look-final-slice look-wizard-r1 look-wizard-r2 look-wizard-r3 look-layout-selection measure-preview \
	offered-faces trials trials-preview trials-geometry trials-parts trials-serve measure-progress-hosted docs-pictures

UV ?= uv
NODE ?= node
# The project's own Python, called directly so that a time limit put on `make` or on this
# command bounds the test process itself, not a `uv run` wrapper.
PY = $(CURDIR)/.venv/bin/python
# A bound on each test, so that a test that hangs fails instead of holding the suite.
NODE_TEST_TIMEOUT_MS ?= 60000
# More flags for Node's test runner, e.g. NODE_TEST_FLAGS=--test-concurrency=2 to bound the files
# run at once on a machine shared with other builders.
NODE_TEST_FLAGS ?=
# Playwright's browsers go where PLAYWRIGHT_BROWSERS_PATH says, unless that folder cannot be
# written (a machine whose /opt/ms-playwright is read-only and holds another revision); then
# into Playwright's own default, ~/.cache/ms-playwright, shared by every checkout.
BROWSERS := $(shell d="$${PLAYWRIGHT_BROWSERS_PATH:-$$HOME/.cache/ms-playwright}"; \
	if [ -w "$$d" ] || { [ ! -e "$$d" ] && mkdir -p "$$d" 2>/dev/null; }; then echo "$$d"; \
	else echo "$$HOME/.cache/ms-playwright"; fi)
export PLAYWRIGHT_BROWSERS_PATH := $(BROWSERS)
# trials-serve: the address the owner's Chrome opens (HOST=0.0.0.0 to reach it from outside
# the machine it runs on).
HOST ?= 127.0.0.1
PORT ?= 8610

# The uv environment and Playwright's Chromium; fails naming the version when Node is older than 24.
install: check-node sync install-browser

check-node:
	python3 $(CURDIR)/scripts/check_node.py $(NODE)

sync:
	$(UV) sync --project $(CURDIR)

install-browser:
	$(PY) -m playwright install chromium

# The fast suite, without a browser window: the page's tests on Node's own runner, in a
# random order (Node prints the seed), then the tools' tests (pytest-randomly prints its seed
# in pytest's header, "Using --randomly-seed=<seed>", so pytest runs without -q, which hides it).
# A passing run of the page's tests prints one line, Node's summary with the seed
# (scripts/quiet-reporter.mjs); a failure prints each failed test whole. NODE_TEST_REPORTER=spec
# prints a line for every test.
test: check-node test-page test-tools

NODE_TEST_REPORTER ?= $(CURDIR)/scripts/quiet-reporter.mjs

test-page:
	$(NODE) --test --test-randomize --test-reporter=$(NODE_TEST_REPORTER) --test-timeout=$(NODE_TEST_TIMEOUT_MS) $(NODE_TEST_FLAGS) '$(CURDIR)/tests/**/*.test.js'

test-tools:
	$(PY) -m pytest $(CURDIR)/tests/python

# The tests in Chromium, after the build: WORKERS tests side by side, each worker with a Chromium of
# its own (`auto`: half of the processors, tests_browser/conftest.py; WORKERS=0 runs one test at a
# time in pytest's own process), in random order (rerun one order with
# PYTEST_FLAGS=--randomly-seed=<seed>), the ten slowest printed at the end.
WORKERS ?= auto
PYTEST_FLAGS ?=
test-browser: build
	$(PY) -m pytest -n $(WORKERS) --dist worksteal --durations=10 --durations-min=1 $(PYTEST_FLAGS) $(CURDIR)/tests_browser

# wizard/dist/ from wizard/src/ and wizard/vendor/.
build:
	$(PY) $(CURDIR)/build.py

# Pictures of the panel as a whole beside the mockup's, at 320, 480, 520 and 680 px, into
# docs/orchestration/phase-2/look/wizard-2/, for a person to look at.
look: build
	$(PY) $(CURDIR)/tests_browser/look.py

# The picture of each kept part as its row will show it, at 88 pixels, drawn by the page's own
# worker in Chromium, into docs/orchestration/phase-2/look/wizard-3/, with the main thread's
# longest hold for each part.
look-parts: build
	$(PY) $(CURDIR)/tests_browser/look_parts.py

# Whether progress reaches the page unheld through the hosts (phase 3): one slice on the front
# server at BASE, followed by its stream and by asking at once. Run by hand, never by a suite; the
# browser's sign-in cookie in PENGUINSLICER_COOKIE.
measure-progress-hosted:
	@test -n "$(BASE)" || { echo "BASE= the front server's address, e.g. https://penguinslicer.popcornpenguins.com"; exit 2; }
	python3 $(CURDIR)/scripts/measure_progress_hosted.py --base $(BASE)

# Every face the wizard offers on each real part, as one pose each, into
# contracts/examples/placement/offered-faces/real-parts.json, which the slice service's
# real-Orca suite slices (the fast suite fails when the committed file differs).
offered-faces:
	mkdir -p $(CURDIR)/../contracts/examples/placement/offered-faces
	$(NODE) $(CURDIR)/scripts/offered-faces.js

# Pictures of the Parts step beside the mockup's, in each state the mockup shows and in the
# screens it never drew, at 320, 480, 520 and 680 px, into docs/orchestration/phase-2/look/wizard-4/.
look-parts-step: build
	$(PY) $(CURDIR)/tests_browser/look_parts_step.py

# Pictures of the Layout step beside the mockup's, in each state the mockup shows, at 320, 480, 520
# and 680 px, into docs/orchestration/phase-2/look/wizard-5b/.
look-layout-step: build
	$(PY) $(CURDIR)/tests_browser/look_layout_step.py

# The layer preview measured in the page on the first trial's three plates and a committed one
# (frames a second, the main thread's longest hold, the first layer, memory, the coarse checks of
# the look) with its test renders at the fixed angles, into docs/orchestration/phase-2/look/wizard-7/.
# The trial's sliced files must be in wizard/trials/sliced/ (wizard/trials/preview/README.md).
measure-preview: build
	$(PY) $(CURDIR)/tests_browser/measure_preview.py

# The Layout view's frame rate while dragging and turning at 150 instances, on this machine, into
# docs/orchestration/phase-2/look/wizard-5b/frame-rate.json.
measure-layout: build
	$(PY) $(CURDIR)/tests_browser/measure_layout.py

# Pictures of the Preview step's slicing card and failures beside the mockup's, in each state the
# mockup shows and in the states it never drew, at 320, 480, 520 and 680 px, into
# docs/orchestration/phase-2/look/wizard-6/.
look-preview-step: build
	$(PY) $(CURDIR)/tests_browser/look_preview_step.py

# Pictures of the Preview step's result and of the Send step beside the mockup's, in each state the
# mockup shows and in the states it never drew (the expired message, warnings, a file the preview
# cannot read), at 320, 480, 520 and 680 px, into docs/orchestration/phase-2/look/wizard-8/.
look-result-send: build
	$(PY) $(CURDIR)/tests_browser/look_result_send.py

# Pictures of the printer-status icon and the printer details beside the mockup's, in each of the
# mockup's printer states and in the states it never drew, at 320, 480, 520 and 680 px, with the
# header's height in each, into docs/orchestration/printer/look/wizard-p1-fake-following-icon/.
look-printer: build
	$(PY) $(CURDIR)/tests_browser/look_printer.py

# Pictures of each configuration screen at 320 and 640 px beside the mockup "before other Onshape
# groups"'s own (docs/mockups/before-other-groups/screens/), with index.html, into
# docs/orchestration/before-other-teams/look/configuration/. Each unit lists its screens in a file of
# its own, tests_browser/look_configuration_<unit>.py. For a person to compare; it passes or fails
# nothing.
look-configuration: build
	$(PY) $(CURDIR)/tests_browser/look_configuration.py

# Pictures of the Settings step, the Send step's printer choice and its lines, the Layout step's
# lines and the printer-status icon with its details for several printers, at 320 and 640 px beside
# the mockup "before other Onshape groups"'s nearest, with index.html, into
# docs/orchestration/before-other-teams/look/printer-choice/. For a person to compare; it passes or
# fails nothing.
look-printer-choice: build
	$(PY) $(CURDIR)/tests_browser/look_printer_choice.py

# Pictures of the Send step with a printer, and of pairing and unpairing in the printer details,
# beside the mockup's, at 320, 480, 520 and 680 px, into
# docs/orchestration/printer/look/wizard-p2-pairing-send/.
look-pairing-send: build
	$(PY) $(CURDIR)/tests_browser/look_pairing_send.py

# Pictures of the Send step after Send (the print card in each stage, waiting, failed, the
# last-print note) beside the mockup's, and the screens it never drew (a print gone quiet, Stop
# following, a cancel too late, a returning page's print), at 320, 480, 520 and 680 px, into
# docs/orchestration/printer/look/wizard-p3-after-send-quiet-last-print-whole/.
look-print-card: build
	$(PY) $(CURDIR)/tests_browser/look_print_card.py

# Pictures of every state of the Send step as the owner asked after his testing (Sat 2026-12-05):
# before sending, each kind of message, the print card at each stage with the printer's figures and
# with only the estimate, each ending just after it ended and on coming back later, at 320 and
# 900 px, with index.html, into OUT (by default docs/orchestration/printer/look/send-step-redesign/).
OUT ?= $(CURDIR)/../docs/orchestration/printer/look/send-step-redesign
look-send-step: build
	$(PY) $(CURDIR)/tests_browser/look_send_step.py $(OUT)

# Pictures of the screens the final review's fixes changed beside the mockup's nearest, at 320 and
# 680 px, into docs/orchestration/printer/look/final-fixes/.
look-final-fixes: build
	$(PY) $(CURDIR)/tests_browser/look_final_fixes.py

# Pictures of the Settings step and advanced settings beside the mockup's, in each state the mockup
# shows, at 320, 480, 520 and 680 px, into docs/orchestration/phase-2/look/wizard-5a/.
look-settings-step: build
	$(PY) $(CURDIR)/tests_browser/look_settings_step.py

# Pictures of the screens the owner's phase 2 review changed on the Parts step, the Settings step
# and in advanced settings, at 320 and 680 px, into docs/orchestration/phase-2-feedback/look/panel-1/.
look-panel-feedback: build
	$(PY) $(CURDIR)/tests_browser/look_panel_feedback.py

# Pictures of the screens batch panel-2 of the owner's phase 2 review changed (the slicing card, the
# sizes, a failure of the service, the Send step with no printer paired), at 320 and 680 px, into
# docs/orchestration/phase-2-feedback/look/panel-2/.
look-panel-2: build
	$(PY) $(CURDIR)/tests_browser/look_panel_2.py

# Pictures of the screens whose words the final review's round 1 changed for the slice service
# ("print the rest later": two Preview failures and an instance beside the plate), at 320 and
# 680 px, into docs/orchestration/phase-2-feedback/look/final-slice/.
look-final-slice: build
	$(PY) $(CURDIR)/tests_browser/look_final_slice.py

# Pictures of the screens the final review's round 1 for the wizard changed (the Layout step's
# status line at the top and messages under the view, the Parts step's red message kept in
# sight), at 320 and 680 px, into docs/orchestration/phase-2-feedback/look/wizard-r1/.
look-wizard-r1: build
	$(PY) $(CURDIR)/tests_browser/look_wizard_r1.py

# Pictures of the screens the final review's round 2 changed, at 320 and 680 px: a plate still
# waiting when the slice service stops, without the line that the slice began again; a slice that
# had begun, with it; the Layout step after one of two too-close parts was removed. Into
# docs/orchestration/phase-2-feedback/look/wizard-r2/.
look-wizard-r2: build
	$(PY) $(CURDIR)/tests_browser/look_wizard_r2.py

# Pictures of the screens the final review's round 3 changed, at 320 and 680 px: the Layout step
# with a tab held, the panel line drawn over the top of the step. Into
# docs/orchestration/phase-2-feedback/look/wizard-r3/.
look-wizard-r3: build
	$(PY) $(CURDIR)/tests_browser/look_wizard_r3.py

# Pictures of the Layout step's selection colour and of a lay carried to every instance of a part
# (items 29 and 30 of the owner's phase 2 review), at 320 and 680 px. Into
# docs/orchestration/phase-2-feedback/look/layout-selection-and-shared-orientation/.
look-layout-selection: build
	$(PY) $(CURDIR)/tests_browser/look_layout_selection.py $(CURDIR)/../docs/orchestration/phase-2-feedback/look/layout-selection-and-shared-orientation

# Pictures of the screens the review of item 22 of the owner's phase 2 review changed (a part waited
# for on the Preview step, the Send tab held after a slice that ended out of date, the configuration
# read again on the Send step), at 320 and 680 px, into
# docs/orchestration/phase-2-feedback/look/invalidation-review/.
look-invalidation: build
	$(PY) $(CURDIR)/tests_browser/look_invalidation.py

# The documentation's pictures (docs/user/pictures.json) of the built page against the scene of
# made-up data (tests_browser/docs_scene.py), each refused when its text shows a word the
# documentation never uses, an address outside the documentation ranges or a name the scene does
# not hold, written to front/src/penguin_front/docs_pages/assets/pictures/ only where their bytes
# changed. CHECK=1 takes them into a scratch folder and names those that differ, writing nothing
# here; ONLY="<name> ..." takes only those. Needs a display (DISPLAY=:99 with Xvfb).
CHECK ?=
ONLY ?=
docs-pictures: build
	CHECK="$(CHECK)" ONLY="$(ONLY)" $(PY) $(CURDIR)/tests_browser/docs_pictures.py

# The two opening trials of phase 2, each its own entry point: both run, even when the
# first fails, and the target fails when either does.
trials:
	@status=0; $(MAKE) trials-preview || status=1; $(MAKE) trials-geometry || status=1; exit $$status

trials-preview:
	$(PY) $(CURDIR)/trials/preview/run.py

trials-geometry:
	$(PY) $(CURDIR)/trials/geometry/run.py

# Writes the trials' made parts (hub-150k.stl, hex-spacer.stl) into wizard/trials/parts/.
trials-parts:
	$(PY) $(CURDIR)/trials/make_parts.py

# Serves wizard/trials/ (with wizard/vendor/ and the real parts beside it) for the owner's timing.
trials-serve:
	$(PY) $(CURDIR)/trials/serve.py --host $(HOST) --port $(PORT)
