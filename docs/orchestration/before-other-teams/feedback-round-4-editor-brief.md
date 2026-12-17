# Brief: bring the specs into line with the mockup (the fourth applied set)

You are the one editor of a set of design documents. The owner iterated on a clickable
mockup through four rounds and has said it is solid; the specs were not changed during
those rounds and now disagree with it. Your job is to make the specs state the design the
mockup shows, plus the decisions the owner gave in words. No product code changes. Do not
touch the mockup (another agent is making one small change to it).

Work in place in the worktree
`/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs` (branch
`feature/before-other-groups-specs`). Do not create another worktree. Commit on that branch
as you finish each document, naming only your own files in each `git add` and `git commit`
(never `git add -A` or `git add .`: another agent is committing in the same worktree). Do
not push.

## Who reads these documents

The owner, in three roles at once: product manager, UI designer, and engineering manager
and tech lead. Each main document must let that reader decide whether the feature is
right: what a user sees and does, in the page's exact words; what is kept where; what can
go wrong and what the user sees then; what is risky or not known. It does not hold command
lists, code names, route paths or test names: those go in the details file beside it.

## The authority, in order

1. [owner-feedback.md](owner-feedback.md), sections 8 to 11: every item, with the owner's
   answers at the end of sections 10 and 11. Where an earlier section (1 to 7) disagrees
   with a later one, the later one wins. The agent's decisions at the end of section 11 are
   to be stated in the specs as decided, in a short section the owner can overrule from.
2. The mockup at its fourth round, `docs/mockups/before-other-groups/` (served at
   `http://127.0.0.1:6240/index.html`; do not start or stop a server), its
   [README](../../mockups/before-other-groups/README.md), and the approved navigation page
   `docs/mockups/before-other-groups/navigation-concept-a.html` with its six rules. The
   mockup is the reference for the look, layout, order and words of the new screens at 320,
   480 and 640 px, as the print wizard mockup is for the wizard. Where the mockup and
   section 11's first item disagree (the line of filament, profile, printer and nozzle at
   the top of every step from Settings on, the Preview and slicing screens included), the
   feedback wins; the mockup is being changed to match.
3. The builders' reports of rounds 2, 3 and 4
   ([2](mockup-round-2-report.md), [3](mockup-round-3-report.md),
   [4](mockup-round-4-report.md)): each lists the places the mockup differs from a spec,
   by spec and section. Use them as your checklist, not as authority.
4. [What Orca does with presets and nozzles](orca-presets-and-nozzles-brief.md) and
   [one nozzle of a two-nozzle printer](one-nozzle-of-two-brief.md): facts, each marked seen
   or not found. Carry that marking into the specs: a statement about Orca or a printer is
   seen (with where) or believed (with what follows if it is wrong).

## The documents

- The top document, [the plan](../../plans/2026-12-15-before-other-groups.md).
- Five specs, each with its details file, in `docs/specs/`:
  `2026-12-15-several-printers-design.md`,
  `2026-12-15-editing-a-groups-configuration-design.md`,
  `2026-12-15-wider-profile-catalog-design.md`, `2026-12-15-group-profiles-design.md`,
  `2026-12-15-other-bambu-models-design.md`.
- **Do not edit** `2026-12-15-sentry-design.md` or its details file: that design is built
  and shipped. Where a change here touches it (what may reach the log or Sentry), say so in
  the spec that makes the change and in its "what this design needs from the others".
- The backlog: the section "Known future work" of
  [the PenguinSlicer plan](../../plans/penguin-slicer-plan.md).

## What changes, in outline

You must find every consequence yourself; this list is the spine.

1. **The configuration area's navigation and anatomy** (owned by the configuration spec):
   the six rules; the sections (Printers, each filament alphabetically, Add a filament,
   History); a filament's screen holding its profiles and its own values; a profile one
   step below its filament; tasks opening as items do, asking before leaving once
   something was typed; one form with one foot on every item; leaving with changes not
   saved; the three widths, with the list on the left from 480 px. "Uploaded files" is not
   in configuration: it stays the built page's control on its one screen. A filament has no
   colour and no place in a menu. Other specs give a gist and link to the owning section.
2. **Nozzles** (owned by the several-printers spec): a nozzle is a size and a flow, with no
   name; a printer's list of nozzles, kept by PenguinSlicer, starting with the one it
   reports; the fitted one as reported; where sizes and flows come from (Orca's catalog);
   the printer's screen as one form with one Save, whose result may arrive in two parts.
3. **A printer's whole serial number, IP address and access code** are fetched from its
   printer connector and shown when its screen opens, on that screen only: three states
   (asking, shown, connector not connected). They are never kept on the server, never
   written to the log or to Sentry (only who asked and when), and held by the page only
   while that screen is open. Everywhere else the earlier rules stand. State what this
   needs: a message to the connector and back, what an older connector does, the
   security section's new line. This relaxes section 6's rules for this one screen; say so
   in the differences section.
4. **Profiles free of nozzles** (owned by the profiles spec): a profile is a filament's, with
   a name, what it is for, a quality in words (Draft, Standard, Fine) and its changes; it
   serves every printer type and nozzle. PenguinSlicer maps the quality word to Orca's print
   settings for the printer type and nozzle size and applies the changes; the page shows
   which Orca print settings it took. Define the mapping as a table made from the catalog,
   with its rule where a nozzle size has one layer height, and state plainly the risk the
   owner accepted: a change tuned on one nozzle may not suit another, and there are no
   per-nozzle exceptions. Orca's named print settings are not picked by a user anywhere; the
   catalog spec's sections on offering process profiles go, and what replaces them is said
   once. A profile's advanced settings: the screen that takes over the configuration area,
   part of the profile's form.
5. **The wizard's steps** (owned by the several-printers spec, with gists elsewhere): the
   Settings step's four choices in order with the fitted nozzle marked and preselected; the
   one line of filament, profile, printer and nozzle at the top of every step from Settings
   on; the Send step showing the nozzle chosen and the nozzle fitted, Send off until the
   printer reports the chosen nozzle, "Slice for the … instead", the nozzle not known; the
   No printer and One printer cases stated beside the several-printers case wherever a
   screen differs.
6. **History** (configuration spec): Download on each entry; "Put back from a file" taking
   any PenguinSlicer configuration file, the question naming the Onshape group and time it
   came from; printers never in the file; what is checked before it is put back; the
   refusal for a file that is not one.
7. **Moving a printer connector to another computer:** no screen; the guide says to copy
   its settings file and pair again; the connector's screen links to the guide. Add the
   guide's section to what must be written.
8. **The backlog:** replace the entry on two-nozzle printers with "one nozzle of a
   two-nozzle printer" (an H2D as a single-nozzle printer on its right nozzle, the
   printer's main one), with what the brief found and what only a real H2D can show. Add
   entries for anything this round defers. Every other document that mentions such work
   links to its entry.
9. **A configuration saved before this work** is converted when first read; no way back
   (the owner's decision for early development). Say what the conversion does to a profile
   that named a process profile.

## Rules for every document

- **The design as it is to be.** No history, no "used to", no rejected options in the body.
  Differences from the code as built, and from the earlier approved text, go in the one
  section each spec already has for them, which is the list of what must change elsewhere.
- **No owner's choice should remain** unless you find one that is truly open; then it gets
  its own section with everything needed to decide from the page (what it is, what the code
  does today with figures, each option, cost, what a user sees, a recommendation, what is
  not known). Do not invent choices to be safe: decide what a tech lead would decide and
  say it. The agent's decisions of section 11 go in one short section, "Decided while
  aligning with the mockup", in the spec that owns each.
- **At most 400 lines** in each main document; detail goes to its `-details.md`, sectioned
  like the main document and linked from it. Details files have no limit but must not
  contradict their main document.
- **One name per thing** across the whole set. Before you finish, audit the terms: nozzle,
  flow, fitted, profile, quality, changes, print settings, printer type, section, item,
  task, band, Onshape group, printer connector. A term is defined in one sentence at first
  use in each main document that uses it. A mechanism is explained once, in the document
  that owns it; others give a gist of one to three sentences and a link to the section.
- **Every sentence a user reads is quoted exactly as the mockup has it,** and obeys the
  rules of [the error report's contract](../../../contracts/error-report.md#rules): the
  printer connector's computer is never placed by distance from the printer ("beside",
  "next to", "near", "by", "at" the printers), only by being on the same network; "plate"
  is not the user's word for the user's work (the built plate-clear line keeps its built
  words). Also: "Onshape group", never bare "group"; never "student", "mentor" or "team"
  in a sentence a user reads; "PenguinSlicer developers"; the page does not explain how
  Bambu Lab products work; short sentences, the actor named, every value existing in that
  case. Where the mockup's sentence breaks a rule, fix the sentence in the spec and list it
  in your report so the mockup can follow.
- Cross-references between Markdown files are real links. Diagrams are `mermaid` fences
  (`flowchart TB`, short node text, no HTML but `<br/>`, no `;` in sequence messages, no
  theme directive). Timestamps are Pacific with weekday and date. Impersonal: no author, no
  "we". Nothing that identifies a person, a document or a machine: invented names and a
  documentation-range address only.
- No time estimates and no priorities.
- Keep what is still true. Do not rewrite a section the mockup rounds did not touch.

## Checks to run before you finish

- `python3 contracts/scripts/check_user_words.py`, `check_no_old_name.py`,
  `check_to_be_built.py` (from the worktree's root, with absolute paths): all ok.
- `wc -l` on every main document: at most 400.
- Every relative link in the documents you changed resolves to a file and, where it names
  a section, to a heading that exists.
- Search the five specs, their details files and the top document for what must be gone,
  and report the counts: nozzle names and "kept nozzle", a profile naming a nozzle or an
  Orca process profile, "Uploaded files" as a section of configuration, a filament's colour
  or place, "Close configuration", the breadcrumb line, the choice about offering process
  profiles, a printers' screen with no Save.

## Rules for commands

- Edit files only with the Edit and Write tools. No file rewrites through an interpreter,
  `sed -i` or a heredoc.
- One plain command per call, with absolute paths. No `cd … && …` chains. No `rm` on a
  path built from a variable. No `eval`, no loops that build command or variable names.
- Reach nothing outside this container.

## Your report

Write `docs/orchestration/before-other-teams/feedback-round-4-applied.md`: for each
feedback item of sections 8 to 11, where it now lives (document and section); each decision
you made that the owner did not, with its reason in a sentence; each mockup sentence you
corrected; anything in the mockup the specs deliberately do not follow, and why; the checks
and their results; what you could not resolve. End with a section "For the owner": at most
fifteen lines, what changed that the owner should know about before reading. Return a
summary of at most 200 words.
