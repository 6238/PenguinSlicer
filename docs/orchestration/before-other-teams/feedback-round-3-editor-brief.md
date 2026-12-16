# Brief: apply the owner's second set of feedback to the six specs

You are the one editor. ROOT is
`/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs`. Everything in
[the first editor's brief](feedback-round-2-editor-brief.md) under "The files you edit",
"Limits" and its command rules binds you too (read it first): the same files, 400 lines a
spec, the design as it is to be, one name per thing, real links, no git, Edit and Write
tools only, one plain command with absolute paths.

## Read

1. [owner-feedback.md](owner-feedback.md): all of it for the owner's words; **apply
   everything from "## 7." to the end of the file.** Sections 1 to 6 are already applied and
   still hold. Lines marked as the agent's are the orchestrator's and stand.
2. [rulings-after-review.md](rulings-after-review.md): the shared model. Update it so it
   stays true (rulings 2, 7, 9 and others change).
3. [feedback-round-2-fixes.md](feedback-round-2-fixes.md), section "For the owner": the
   owner approved those decisions, except that text on the page now says "Onshape group".
4. `/home/agent/.claude/skills/reviewing-a-document/lenses.md`, and
   `ROOT/contracts/error-report.md` "Rules" (the rules for sentences a user reads, with the
   two newest: the printer connector's computer is never placed by distance; "plate" is not
   the user's word for the user's work).
5. For G-Flex PETG as built: `ROOT/docs/plans/2026-12-14-g-flex-petg-filament-plan.md` and
   what it links.

## What to apply, with the orchestrator's rulings where section 7 left a point open

1. **Text on the page says "Onshape group".** Every quoted sentence in the twelve files.
   Built sentences that say "this group" or "the group" are reworded by this work: say so
   once, as a requirement, in the configuration spec (it owns the configuration area) and
   list the built sentences under its differences from the code; the backlog entry on the
   rename keeps only the documents, CLAUDE.md, the contracts' prose and code names.
2. **Files, not a database:** one or two sentences of design with the reason, in the
   configuration spec: conditional writes need no lock; reconsider when one change must span
   several files or a question must span Onshape groups.
3. **The configuration area's muted line always reads the same,** "Shared by everyone in
   6238 (Popcorn Penguins)." in the example; no other text before a first save.
4. **Put back is the design;** History holds at most 100 entries, each keeping what Put back
   needs. The choice section goes.
5. **The configuration stores an Onshape group's differences from the built-in default**
   (added, removed, changed). The configuration spec owns the shape and states: an entry
   added to the built-in default appears for every Onshape group that has not removed it,
   with a History entry naming PenguinSlicer as who added it; what an Onshape group removed
   stays removed; an Onshape group that never saved and one that has behave alike. Rulings
   to apply: Put back restores the Onshape group's differences as of that entry, over the
   built-in default as it is now; an entry the built-in default drops follows the existing
   rule for an entry no longer offered (ruling 9) for an Onshape group whose profile uses
   it, and simply leaves for the others; the one configuration saved whole today is turned
   into differences at the deploy, with a test. Work it through every spec that reads the
   configuration (the catalog's offered list, profiles, printers "for download", Sentry's
   names). Where you must decide something the owner did not, choose the simplest rule and
   list it in your report.
6. **Catalog choices settled.** Every process profile Orca ships for an Onshape group's
   printers can be chosen when editing a profile; none is enabled one by one. A filament
   with no High Flow form on a High Flow nozzle is offered with its standard values, as Orca
   does. Both choice sections go. Rewrite the text around them so a reader who has never
   seen Orca follows: a process profile is Orca's print settings for one printer and nozzle
   (layer height, speeds, walls); a profile is what a user picks on the Settings step.
   "Configuration profile" must not survive as a second name for "profile".
7. **Filament changes are stored in the profile itself.** There is no separately named
   Onshape group's filament profile: a profile holds its catalog filament, its process
   profile for each printer profile, the print settings it changes and the filament settings
   it changes, one value for each nozzle flow. Remove the named filament profile and all
   that hangs on it from every spec: its naming choice, the limit of 40, its list and rename
   in the Filaments section, its removal question, sharing between profiles, its hidden id,
   its Sentry name, the slice service fields that name it (the slice service still builds
   the filament settings at each slice from the catalog filament and the changed settings,
   with the same checks). The save that the slice service checks is one that adds or changes
   a profile's changed settings or its chosen process profiles. The temperature ceiling with
   its note is the design; its choice section goes. No owner's choice remains in the
   group-profiles spec.
8. **G-Flex PETG works the same way as a profile an Onshape group makes:** an entry of the
   built-in default in that same shape, over its catalog filament with its changed filament
   settings. Read how it is built today (an own filament profile, the built-in default's
   third filament, the Settings step's filament choice, the Send step's match of a spool by
   material, the sends report) and state the design: what a user picks, and what name and
   material the Settings step, the Send step and the sends report show for it. Put what
   changes from the code as built in the group-profiles spec's differences section. List
   what you decided in your report as a question for the owner.
9. **A profile made on the page can become one distributed with PenguinSlicer by a copy.**
   State as a requirement with its check, in the group-profiles spec: the shape a page-made
   profile is saved in is the shape the built-in default holds; a command (named in the
   details file, *proposed*) takes a named profile from an Onshape group's configuration and
   writes the built-in default's entry; a test round-trips one. With item 5 it then reaches
   every Onshape group that has not removed it.
10. **The page does not explain how a Bambu Lab product works.** The sentences about LAN
    Only Mode, Bambu Handy, Bambu Studio and firmware updates leave the page; the page says
    what PenguinSlicer needs and links a guide page, which this work writes (name it; the
    guide's content is listed in the details file, not written here). Search every spec for
    other page text that explains a Bambu Lab product or an Orca concept and move it the
    same way.
11. **Short sentences.** Shorten the P2S sentence and the believed-model sentence the owner
    quoted, and every other new sentence a user reads that runs past two short sentences:
    what was seen, what to do. **"PenguinSlicer developers", never "the people who run
    PenguinSlicer",** everywhere a user reads.
12. **Fault sentences for the X1, P1 and A1 come from Bambu Lab's server:** fetched once by
    a command at a release and committed, never by a running service. The choice section
    goes; the unsettled question of whose terms cover the tables stays as a risk; say what a
    user sees for a code with no sentence.
13. **The one owner's choice left** in the six specs is the Sentry spec's (one Sentry
    project or two). Leave it. "What the owner must do" in each spec and the top document's
    list of the specs say so truthfully.

## When done

Search all twelve files and the top document for: "group's filament profile", "filament
profile" used for the removed thing, "configuration profile", "the people who run", "this
group", "the group" inside quoted sentences, "The owner's choice" (only Sentry's remains),
"LAN Only Mode" inside quoted sentences. Run `python3 contracts/scripts/check_no_old_name.py`
and `python3 contracts/scripts/check_user_words.py` with ROOT as working directory, and
`wc -l` on the six specs. Write `ROOT/docs/orchestration/before-other-teams/feedback-round-3-applied.md`:
per numbered item, what changed and where; every decision you made that the owner did not;
anything not applied and why; the check outputs. Final message: at most six lines.
