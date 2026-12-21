# Brief for a unit of the user documentation's build

You build one unit of [the plan](2026-12-21-documentation-plan.md). Your message names the unit.

## Where you work

- **Your worktree.** ROOT is `/repos/popcornpenguins/penguin-slicer/.worktrees/doc-<unit>`, on the
  branch `build/doc-<unit>`, made from the integration branch `feature/docs-site`. Work only in
  ROOT.
- **Who merges.** The orchestrator merges your branch into the integration branch. Other units run
  at the same time in their own worktrees, and the integration branch and `main` may move while you
  work. Never merge, rebase, push, or touch `main` or another branch.
- **Committing.** Commit on your branch with plain messages, naming each file you add. Never use
  `git add -A` or `git add .`.

## Read first

- From the plan: "Terms of this plan", your unit's section under "Units", "Shared files and their
  owners", and your unit's rows of "Verification".
- [The design](../specs/2026-12-21-documentation-design.md) whole.
- The sections of [the details](../specs/2026-12-21-documentation-design-details.md) that your
  unit's section names.
- `docs/user/README.md`, once `skeleton` has landed it: the formats, the marks and the commands.
- `CLAUDE.md` whole, and the `README-details.md` of each component you change. A details file is
  long: read the sections your work touches.

## Rules

- **Your files only.** Edit only the files your unit owns, as "Shared files and their owners"
  lists them. Do not change a shape `skeleton` settled: the page ids, the help ids and their screen
  keys, the picture names, the dialects, the line names, or the check's command line. If you must,
  stop and say so in your final message.
  - If your render changes `docs/user/published.json`, `order.json` or `redirects.json`, stop and
    report it; do not commit it.
  - Write the choices you settle into your build record only. The `documents` unit carries them
    into the components' documents.
- **Test-first.** Write each test before the code that passes it, and see it fail. Each behaviour
  is tested once, at the lowest level that can show it. Every failure a caller can see is an error
  report, with a test that produces it on purpose.
- **The quality bar's firm rules** (`CLAUDE.md`, "The quality bar"):
  - no test sleeps or waits on a real interval: time is a fake clock, or a setting the test sets
    near zero with its default unchanged;
  - no test's length is set by a production timer, and no test passes or fails by its duration;
  - no fixed port; tests pass in any order and any number of runs;
  - no test reaches anything outside the container;
  - a passing run prints under a hundred lines;
  - a test that fails once is fixed at its cause, never retried or skipped.

  Never weaken an existing test or check to make it pass: stop and report.
- **Never a real outside service.** No call to Railway, Cloudflare, Sentry, Onshape, Bambu Lab,
  GitHub, a package index or a printer. Never print a secret. Nothing real goes into a file or a
  picture: no serial number, IP address, access code, mail address, person's, document's or
  organisation's name from a real system. The repository and the documentation site are public.
- **The real Orca is not needed by any unit of this build.** Do not run it. If something seems to
  need it, stop and report. If it is ever run, it runs only under the lock
  `/var/tmp/penguin-locks/real-orca.lock`, through `make -C ROOT/slice test-orca-locked`, one at a
  time. Never run `make -C ROOT/slice install`, `install-orca` or `orca-source`.
- **Browsers.**
  - Start a browser suite, the pictures command or the joined suite only when your message says
    the browser slot is yours: one runs at a time across the build.
  - Each needs the virtual display, `Xvfb :99`, with `DISPLAY=:99` set on the command. If `:99` is
    not running, say so rather than starting a second one.
  - When `make -C ROOT/wizard install` fails at its browser, set `PLAYWRIGHT_BROWSERS_PATH` to
    `~/.cache/ms-playwright`, as `CLAUDE.md` says.
  - Never put an address-space limit on a run that starts Chromium.
- **Commands.**
  - Edit files with the Edit and Write tools only, never through an interpreter or a heredoc.
  - One plain command per call, with absolute paths, `make -C` and `git -C`.
  - No `cd … &&` chains.
  - No `rm` on a path built from a variable: use literal paths, or a tool's own overwrite flag.
  - No `eval` or `sh -c` with a built string.
  - No `pkill` or `killall` by name: stop a process you started by its pid.
  - Never put `timeout` in front of `make` or `uv run`, since that kills the wrapper and leaves
    pytest running.
- **Environments.** In a fresh worktree, run `make -C ROOT/<component> install` for each component
  you change: `front`, `wizard`, `docs/user` and, for the joined suite, `together`. Use the shared
  uv cache, and never prune it.

## Writing a documentation source

Every documentation page and help text is written to the brief below, the owner's writing prompt,
verbatim:

> Be complete and write for a person who has 3D printed before and knows Onshape, and is learning how
> PenguinSlicer works and how it handles problems. Be careful to not sound like AI: use active voice,
> be specific, keep sentence structure simpler.
>
> Write in a direct, practical, conversational style with understated confidence. Use plain English,
> active voice, and concrete examples. Explain not just what something does, but why it matters or
> how to think about it. Be intellectually honest about limitations, nuances, and trade-offs.
>
> Assume the reader is intelligent but may be unfamiliar with the subject. Use concise paragraphs,
> descriptive headings, and bullets where they improve readability.
>
> Avoid marketing hype, corporate jargon, filler, excessive emphasis, and generic AI-sounding
> language. Sound like an experienced, thoughtful person explaining something to a colleague rather
> than a marketer selling a product. Prioritize clarity over cleverness and substance over polish.

And the project's rules for sentences a user reads
([Rules](../../contracts/error-report.md#rules) of the error report's contract):

- **Say it as a support engineer would say it aloud.** Name who does what, in the words people use
  (offline, online, connect, rejected, restart, network, access code). Say what was seen, never a
  guessed cause.
- **Steps.** A step is one action that a person who has never seen this printer or this program can
  do exactly. It says where ("on the printer's screen", "in the Printers section"). A list of steps
  ends with what the reader sees when it worked.
- **The printer connector's computer is placed by its network,** never by its distance from the
  printer: "the computer running the printer connector", "on the same network as the printer".
  Never beside, next to, near, by or at the printer.
- **Words.**
  - "Plate" is not the user's word for the user's work: speak of the parts and of what "can be
    printed together".
  - "Onshape group", never "group" alone.
  - A name stands as it is, never in quotation marks.
  - No contractions.
- **Banned words.** Never "student", "mentor", "team", "FRC" or "6238", in any page, help text,
  picture or scene. The reader is "you"; the others in the Onshape group are "other users".
- **Quoting.** Quote a sentence the product shows in double quotes, exactly as the code writes it.
  Write a button or screen name in bold. Quote Orca's or the printer's own words only after "Orca
  Slicer:" or "The printer says:".
- **Terms and links.** Define each term at its first use on a page, or link it to the glossary. On
  a how-to page, never repeat a reference page's lists: link to it.
- **Only what is true as built.** The details' writers' brief carries the list of known limits and
  unproven items. Describe what the product is designed to do, never what a printer was seen doing,
  and say plainly where an unproven item touches what the reader does. Read the code as built for
  every sentence you quote.

## Your build record

Write `docs/orchestration/documentation/build/<unit>.md` in your worktree, and commit it with your
work. It holds:
- what you built;
- every choice you settled that the spec left to the builder, with its reason;
- every figure you measured, with what and where;
- every test you added;
- anything you found wrong in the spec or the plan;
- what you could not finish.

## When you are finished

You are not finished while any background work of yours is still running, or while any file of
yours is uncommitted. Wait for your own runs to end. Commit everything. Stop every process you
started, and remove the scratch folders you made.

Then end with a final message of at most 20 lines:
- the commits;
- the tests added, and the suites run with their results;
- the choices settled;
- what needs the orchestrator: a file you needed and do not own, or a shape you think must change.
