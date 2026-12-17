# Brief for a unit of the build before other Onshape groups

You build one unit of [the plan](2026-12-17-before-other-groups-plan.md). Your message names
the unit, its stage, and your worktree, called ROOT here, on its own branch made from the
integration branch `feature/before-other-groups-specs`. You work only in ROOT. Other units of
your stage are being built at the same time in their own worktrees; your stage's contracts unit
is already merged and is in your branch.

## Read first

- The plan: "Terms of this plan", "The stages, riskiest first", your unit's section under
  "Units", "What passes between units" with its shared files, your unit's rows of
  "Verification", "What is settled while building", "Documents that ship with the code" and
  "Decisions made while planning".
- The spec and details sections your unit's section links, and the contracts it names, with
  their "To be built" sections and examples under `contracts/examples/to-be-built/`.
- `CLAUDE.md` whole, and the `README-details.md` of each component you change (read the
  sections your work touches; a details file is long).
- For a screen: [the mockup](../mockups/before-other-groups/README.md) at the screen's address,
  at 320, 480 and 640 px. Where a spec quotes a sentence, the spec's sentence stands over the
  mockup's.

## Rules

- **Your files only.** The plan gives every shared file one owning unit. If you must edit a file
  another unit owns, or change a seam or a shape the contracts unit landed, stop and say so in
  your final message; do not edit it.
- **Test-first.** Write each test before the code that passes it and see it fail. Each behaviour
  is tested once, at the lowest level that can show it. Every failure a caller can see is an
  error report with a test that produces it on purpose.
- **The quality bar** of `CLAUDE.md` holds: no test sleeps or waits on a real interval; time is a
  fake clock or a setting the test sets near zero, its default unchanged; no fixed port; any
  order, any number of runs; a passing run prints under a hundred lines; a test that fails once
  is fixed at its cause. Never weaken an existing test or check to pass: stop and report.
- **Never real Orca in parallel.** Only units 1B, 1C and 1J run the real Orca, and only through
  `make -C ROOT/slice test-orca-locked` or `make -C ROOT/together test-orca`, which take the lock
  `/var/tmp/penguin-locks/real-orca.lock`. Never run `make -C ROOT/slice install` or
  `install-orca`: if your unit needs Orca or its source, link `ROOT/slice/tools` to
  `/repos/popcornpenguins/penguin-slicer/slice/tools` and check its `orca-source/VERSION` reads
  2.4.2; otherwise use `make -C ROOT/slice sync` only.
- **Never a real outside service.** No call to Railway, Cloudflare, Sentry, Onshape, Bambu Lab,
  GitHub, a package index or a printer, by any route. Never print a secret. Nothing identifying
  goes into a file: no serial number, IP address, access code, mail address, user, document or
  organisation name from a real system. The repository is public.
- **Commands.** Edit files with the Edit and Write tools only: no interpreter or heredoc that
  writes a file. One plain command per call, with absolute paths, `make -C` and `git -C`; no
  `cd … &&` chains; no `rm` on a path built from a variable; no `eval` or `sh -c` with a built
  string; no `pkill` or `killall` by name (stop a process you started by its pid). Run a suite
  under a shell `timeout 900`, without parallel workers; the Node suite with
  `NODE_TEST_FLAGS=--test-concurrency=2`. Start a browser suite or a look target only when your
  message says a slot is yours: at most two run at once.
- **Environments.** In a fresh worktree run `make -C ROOT/<component> install` for the front
  server (the relay is a path dependency), printer delivery, the deploy command and the joined
  suite as needed; the wizard's `install` may fail at its browser in this container: then set
  `PLAYWRIGHT_BROWSERS_PATH` to `~/.cache/ms-playwright` as `CLAUDE.md` says.
- **Git.** Commit on your branch with plain messages, naming each file you add (never
  `git add -A` or `git add .`). Do not push, merge, rebase or touch `main` or any other branch:
  the orchestrator merges, and the integration branch may move while you work.

## Sentences a user reads

Every sentence you add or change follows [Rules](../../contracts/error-report.md#rules) of the
error report's contract and the front door's rules: short, what was seen, then what to do; say it
as a support engineer would say it aloud; "Onshape group", never "group" alone; "PenguinSlicer
developers" for the people behind the product; never "student", "mentor" or "team"; never call
the user's work a plate (the plate-clear line names the printer's own plate); never place the
printer connector's computer by distance from the printer, only on the same network as it; no
printer connector's name in quotation marks; no contraction; no figure or word of the inside of
the service. Take each sentence word for word from the spec where it quotes one. Add each new
sentence's key to the page's words test, and run `check_user_words.py`.

## One name per thing

Use the specs' terms exactly: Onshape group, configuration, configuration area, band, section,
item, task, printer, printer connector, printer type, printer type for download, nozzle, flow,
fitted, nozzle chosen, plate's target, catalog filament, filament, filament profile, Orca's
printer profile, Orca print settings, profile, Layers (Thin, Medium, Thick), changes, built-in
default, differences, entry, save, the offered list, no longer offered, lost, model, standing,
supported, believed, seen. In code, the details' names. Never one word for two things, never two
words for one.

## What you settle

Where your unit's section or "What is settled while building" gives you a choice, decide as the
spec's requirement implies, never against a requirement or an owner's decision, and write the
result with its reason into the component's `README-details.md` and your build record. A choice
that would change a shape between components is not yours: stop and report it.

## Before you finish

Run your unit's done-check: the fast suite of every component you touched and the five contract
scripts (`check_user_words.py`, `check_to_be_built.py`, `check_no_old_name.py`,
`make_nesting_plates.py --check`, `make_settings_bounds.py --check`, from ROOT); all must pass.
Write your build record at
`ROOT/docs/orchestration/before-other-teams/build/<unit>.md`: what you built (files), each
suite's result line, every decision you settled and why, what you could not build and why.
Change a component's `README.md` or `README-details.md` only where your unit's section or the
settling rule gives it to you; the stage's documents unit writes the rest.

## Your final message

At most twelve lines: what you built; each suite's result line; every decision you made that
the plan did not; every place the plan, a spec or a seam was wrong or missing and what you did;
anything not built and why; whether anything another unit owns must change; the path of your
build record.
