# Brief: fix what the second review found (the fourth applied set)

You are the fixer after the second and last review of a set of design documents: the top
document [the plan](../../plans/2026-12-15-before-other-groups.md) and five specs in
`docs/specs/` (`2026-12-15-several-printers-design`,
`-editing-a-groups-configuration-design`, `-wider-profile-catalog-design`,
`-group-profiles-design`, `-other-bambu-models-design`), each with its `-details.md`. Never
edit the Sentry design or anything under `docs/mockups/`. No product code changes. A build
starts from these documents as soon as you finish, with the owner away.

Work in place in the worktree
`/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs` (branch
`feature/before-other-groups-specs`); no other worktree; commit naming only your own files;
do not push.

## Read first

1. [The second review](reviews/feedback-round-4-second-review.md): 12 findings. Fix every
   one, everywhere it appears, or say in your report why one is not a defect.
2. [The editor's brief](feedback-round-4-editor-brief.md) (its rules for every document
   bind you) and [the first fixer's brief](feedback-round-4-fixes-brief.md) (its rulings
   stand except where changed below).
3. [owner-feedback.md](owner-feedback.md) sections 8 to 12, the authority.

## Rulings

- **The choice of layers (was "quality").** Its words collide with built-in profiles named
  Draft and Standard, so the choice is renamed, on the page and in the documents: the
  profile's **Layers**, with the values **Thin**, **Medium** and **Thick**. "Quality",
  "Draft", "Standard" and "Fine" no longer name this choice anywhere (they remain only as
  names of profiles and of Orca print settings). This is the orchestrator's decision: state
  it as decided, and list it first under "For the owner" in your report as his to overrule.
- **The table of layers.** One row for each printer type and nozzle size, naming the Orca
  print settings for Thin, Medium and Thick. Where Orca has three general-purpose sets for
  that printer profile, they are Thin, Medium and Thick in order of layer height (the H2S's
  0.6 mm nozzle: 0.18, 0.24 and 0.30 mm, seen). Where it has more, Medium is the one Orca's
  printer profile names as its default and Thin and Thick are the next thinner and thicker.
  Where it has fewer, a missing word takes the nearest set and the page's quiet line says
  which was taken. Strength and High Quality families are never taken. The table is data,
  made and checked while building.
- **The conversion changes nothing a user can measure.** With the table above, every
  built-in default profile, Pulley included, converts to a profile that slices to the same
  result as before on the printer type and nozzle it was made for. Remove the Pulley
  exception and every statement that Pulley changes; the requirement and its test (each
  built-in default profile's sliced output equal before and after) stand without exception.
- **A save is never refused for a printer's or a nozzle's limit.** A profile serves every
  printer type and nozzle, so limits that depend on them are checked where the printer and
  nozzle are known: at the Settings step, before slicing, with the one sentence the first
  fixer's brief ruled and Next off. A save is refused only for what is wrong whatever the
  printer (a value outside the table of settings' own bounds, a name taken). Make the two
  details files agree, give the sentences, name the tests.
- **"Offered list"** has one definition across the set; choose the catalog spec's, since it
  owns the term, and make the plan follow.

Everything else in the review you settle yourself, as a tech lead would, and list.

## Checks before you finish

- `python3 contracts/scripts/check_user_words.py`, `check_no_old_name.py` and
  `check_to_be_built.py` from the worktree's root: all ok.
- `wc -l` on each of the five main specs: at most 400.
- Every relative link in a changed document resolves, heading anchors included.
- A search across the set for "quality", "Draft", "Standard", "Fine" used for the choice of
  layers, for the Pulley exception, and for "offered list", with counts in your report.

## Rules for commands

Edit files only with the Edit and Write tools (no interpreter rewrites, `sed -i` or
heredocs); one plain command per call with absolute paths; no `cd … && …` chains; no `rm`
on a path built from a variable; no `eval`; never `git add -A` or `git add .`; reach
nothing outside this container; do not run suites that use the real Orca.

## Your report

Write `docs/orchestration/before-other-teams/feedback-round-4-second-fixes.md`: each
finding by its number with what was done; each decision you made beyond the rulings; every
place the mockup must now follow the specs (screen and sentence), as a list the build will
use; the checks' results; what remains open. End with "For the owner", at most twelve
lines. Return a summary of at most 200 words.
