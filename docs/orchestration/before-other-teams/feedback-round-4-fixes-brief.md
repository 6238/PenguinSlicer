# Brief: fix what the first review round found (the fourth applied set)

You are the fixer of a set of design documents: the top document
[the plan](../../plans/2026-12-15-before-other-groups.md) and five specs in `docs/specs/`
(`2026-12-15-several-printers-design`, `-editing-a-groups-configuration-design`,
`-wider-profile-catalog-design`, `-group-profiles-design`, `-other-bambu-models-design`),
each with its `-details.md`. Never edit the Sentry design or anything under
`docs/mockups/`. No product code changes.

Work in place in the worktree
`/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs` (branch
`feature/before-other-groups-specs`); no other worktree; commit naming only your own files;
do not push.

## Read first

1. The two reviews: [the owner's read](reviews/feedback-round-4-owners-read-review.md)
   (20 findings) and [buildability](reviews/feedback-round-4-buildability-review.md)
   (16 findings). Fix every finding, or say in your report why one is not a defect. Verify
   a finding against the files before changing anything for it.
2. [The editor's brief](feedback-round-4-editor-brief.md): its rules for every document
   (who reads them, the design as it is to be, 400 lines, one name per thing, quoted
   sentences and their wording rules, links, no estimates) bind you too.
3. [owner-feedback.md](owner-feedback.md) sections 8 to 11, the authority. Its last
   entries were added after the editor finished and are yours to apply:
   - the six "agent's decisions" are **approved by the owner**: state them as decided, in
     the body where each belongs, with no "to overrule" framing; the section "Decided while
     aligning with the mockup" goes or shrinks to what a reader needs;
   - no quotation marks around a printer connector's name in any sentence a user reads
     (list the mockup screens that still have them in your report);
   - the quality tables are checked during the build, and the interactions between
     printers, nozzles, filaments and profiles will be revised with experience;
   - Download works inside Onshape as sliced files already download there (seen); the file
     chooser for "Put back from a file" is to be tested during the build (believed).

## Rulings on the findings that need a decision

These are the orchestrator's, made in the owner's spirit ("check during the build; we will
revise with experience"). Apply them; do not open an owner's choice for them.

- **Terms.** "Printer type" is one thing only: a model (Bambu Lab H2S), which is what the
  page's "Printer type" menu lists. Orca's profile for a model and a nozzle size is "Orca's
  printer profile" in documents and never appears on the page. "Orca print settings" (always
  with "Orca") is Orca's named set, as in the page's quiet line naming which were taken; a
  single value is "a setting"; what a profile holds is "its changes"; the screen is
  "advanced settings". Audit the whole set for both failures after the change.
- **The quality rule.** The mapping is a table kept as a file, one row for each printer
  type and nozzle size, naming the Orca print settings for Draft, Standard and Fine.
  Standard is the set Orca's printer profile names as its default. Draft is Orca's
  general-purpose set at the next thicker layer height for that printer profile and Fine at
  the next thinner, whatever family word Orca gives it ("0.24mm Draft", "0.16mm Optimal");
  where Orca has none, the word takes Standard's and the page's quiet line says so. State
  the rule, the H2S rows as seen, the other types as believed, and that the table is made
  and checked while building (a test holds every row to a set that exists in the catalog
  and fits that printer profile). Do not print a full table in a main document.
- **What a profile's changes may hold.** Layer height and line widths follow the nozzle and
  the quality word and are not changes a profile holds. Any other change that the slice
  service's check refuses for the chosen printer type and nozzle is caught before slicing:
  the Settings step shows one sentence naming the profile, the setting and the limit, and
  Next is off until another nozzle or profile is chosen. Give the sentence, and name the
  test in the details. The exact list of settings that follow the nozzle is settled while
  building; say so.
- **Converting a saved configuration.** The requirement is the outcome: after conversion,
  each built-in default profile slices to the same result as before on the printer type and
  nozzle it was made for (the existing test that holds G-Flex PETG's sliced output equal
  must still pass), which means the conversion keeps as changes every value that differed
  from the Orca print settings the quality word now takes, not the layer height alone. An
  Onshape group's own saved profile is converted by the same rule. State it as a
  requirement with its test; the technique is the builder's.
- **Fetching a printer's three values.** State the wait honestly (until the printer
  connector's next sync: up to about ten seconds while a printer prints; give the built
  figures from the contract) and the cases: asking, shown, the printer connector not
  connected, and no answer (a front server restart, a deploy with two relays, an older
  printer connector that does not know the request), where the screen says "Shop did not
  answer." with **Try again**. A request lives only in memory and is never retried by the
  server. Keep the rule that the values are never kept, logged or sent to Sentry, and name
  in the details what holds each of the three (the log's withholding rule, Sentry's never
  list, a test with planted values).
- **One Save in two parts.** Use the built connection change's own result words and
  refusals from its contract; map each to the sentence the printer's screen shows; say what
  the screen shows when the first part is saved and the second fails, and that a repeated
  Save is recognised.
- **Risks belong in main documents** where a decision depends on them (the file chooser
  inside Onshape's panel; the quality table believed beyond the H2S; a change tuned on one
  nozzle used on another), each in one or two sentences, with the detail in the details
  file.

Everything else in the reviews you settle yourself, as a tech lead would, and list.

## Checks before you finish

- `python3 contracts/scripts/check_user_words.py`, `check_no_old_name.py` and
  `check_to_be_built.py` from the worktree's root: all ok.
- `wc -l` on each main document: at most 400.
- Every relative link in a changed document resolves, heading anchors included.
- A search for each term the rulings fix, with counts in your report.

## Rules for commands

Edit files only with the Edit and Write tools (no interpreter rewrites, `sed -i` or
heredocs); one plain command per call with absolute paths; no `cd … && …` chains; no `rm`
on a path built from a variable; no `eval`; never `git add -A` or `git add .`; reach
nothing outside this container; do not run suites that use the real Orca.

## Your report

Write `docs/orchestration/before-other-teams/feedback-round-4-fixes.md`: each finding of
each review by its number, with what was done or why it is not a defect; each decision you
made beyond the rulings; the checks' results; what remains open. End with "For the owner",
at most twelve lines. Return a summary of at most 200 words.
