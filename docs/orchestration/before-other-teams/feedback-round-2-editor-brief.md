# Brief: apply the owner's feedback of Wed 2026-12-16 to the six specs

You are the one editor of a set of documents. Work only in
`/repos/popcornpenguins/penguin-slicer/.worktrees/before-other-teams-specs` (called ROOT
below). Do not commit, push or touch git. Edit files with the Edit and Write tools only: no
file rewrites through an interpreter or heredoc, no `rm` on a path built from a variable, no
`cd ... && ...` chains; run one plain command with absolute paths at a time.

## Read first, in this order

1. `ROOT/docs/orchestration/before-other-teams/owner-feedback.md`, **section 6** (everything
   from "## 6." to the end). This is what you apply. Lines marked "agent's reading",
   "agent's notes" or "agent's proposal" are the orchestrator's and stand unless section 6
   later says the owner decided otherwise. Later entries override earlier ones (for example:
   Remove is allowed at any time; the last four characters of the serial number rest on the
   server).
2. `ROOT/docs/orchestration/before-other-teams/rulings-after-review.md`: the shared model of
   the six specs. Section 6 changes rulings 8, 11, 12 and any that mention two-nozzle
   models. Update the rulings file to match, so it stays true.
3. `ROOT/docs/orchestration/before-other-teams/spec-writers-brief.md`: what a spec is, who
   reads it, the owner's writing prompt, which spec owns what.
4. `/home/agent/.claude/skills/reviewing-a-document/lenses.md`: the definition of done.

## The files you edit

- `ROOT/docs/specs/2026-12-15-*-design.md` (six) and `...-design-details.md` (six)
- `ROOT/docs/plans/2026-12-15-before-other-groups.md` (the top document)
- `ROOT/docs/plans/penguin-slicer-plan.md`, section "Known future work" only (backlog entries)
- `ROOT/docs/orchestration/before-other-teams/rulings-after-review.md`

Nothing else. Do not edit the contracts, the checks, CLAUDE.md, the code or any other
document: another agent does the contract and the word check.

## What to apply (section 6 is the authority; this is the checklist)

1. **Rename "group" to "Onshape group"** in the prose of the six specs, their details files
   and the top document, written in full every time ("an Onshape group's printers", "an
   Onshape group's filament profile", "every user of the Onshape group"). Define it in one
   sentence at first use in each main document: the Onshape company or classroom whose users
   share one configuration and its printers. Leave unchanged: file names and link targets;
   names in the code and contracts quoted in details files (`config/<group>.json`, field
   names); the titles of other existing documents; and the words inside a quoted sentence a
   user reads, which keep whatever the built wizard says today (check the wizard's guide,
   `ROOT/wizard/README.md`, for how the page names the group; a quoted sentence usually
   names the group itself, such as "6238 (Popcorn Penguins)"). Make sure no phrase can be
   read as "a group of printers".
2. **The two decided choices of several-printers** (the printer is also chosen on the Layout
   step's line of figures; no limit on who sends to a printer at a home, the place named at
   the press) become the design in the body. Their "The owner's choice" sections go; the
   reason for each stays where short. Same for other-models' choice on two-nozzle models.
3. **Two-nozzle printers are omitted entirely.** Not in the catalog (no slicing, no
   download), not sent to; one added as a printer shows as not supported in the
   configuration area only. The catalog spec's counts change: derive the real figures from
   the catalog spec's details file and the profile data under `ROOT/slice/` if it is there
   (how many of the 78 printer profiles and of the process profiles belong to the H2D, H2D
   Pro and X2D); if you cannot derive a figure, say in your report which figure is not
   derived and write the sentence without inventing one. One backlog entry says what the
   work is (the nozzle choice in slicing, at the Send step and in the start command).
4. **A printer PenguinSlicer does not support appears only in pairing/adding and in the
   configuration area.** It is absent from the Send step's printer choice, the Layout step's
   choice, the printer-status icon's counts and the printer details. That it is not
   supported is said when it is added and shown on the printers' screen. A believed model
   (X1, P1, A1) is supported: it appears and can be sent to, and its "has not printed on a
   ... yet" caution moves off the Send step into adding and the configuration area. The
   printer states table (several-printers) and the model table (other-models) change
   together and must agree row for row. The rule for which printer a plate starts on skips
   printers that are not supported. The section "The printer-status icon" otherwise stands
   as written: the owner agreed with it.
5. **Messages.** "Garage printer has not told PenguinSlicer which Bambu Lab model it is."
   loses its second sentence everywhere it appears.
6. **No "plate" in any quoted sentence a user reads**, in all twelve files. Read
   `ROOT/wizard/README.md` around the phrases "does not use "plate" broadly" for how the
   wizard words it instead (parts, "can be printed together", "Remove all parts") and reword
   each sentence so it still says exactly what happened and what to do. "Plate" stays the
   term in the documents' own prose. Existing built sentences the specs quote unchanged from
   the wizard as built may keep their words only where the spec says the sentence is not
   changed by this work.
7. **No sentence places the printer connector's computer by distance** (next to, beside,
   near, by, at the printers). It says the computer is on the same network as the printer
   and can reach it there. Known places: several-printers "Adding a printer connector",
   editing-a-groups-configuration around its step 1. Search all twelve files.
8. **Removal.** A printer can be removed at any time: printing or not, its printer connector
   online or offline. A printer connector can be removed at any time, online or offline.
   Remove is never off. Say what a user sees: an offline connector's printer leaves the page
   at once and the connector drops it at its next contact; a print going on a removed
   printer keeps printing and PenguinSlicer stops following it; a removed printer connector
   loses its access at once and, when it next runs, is told it was removed and clears its
   printers; until then the serial number, address and access code stay in that computer's
   settings file, which the server cannot reach. Both removals are History entries.
9. **Removal and adding are robust to restarts and an intermittent network.** In the spec,
   state the requirement and how it is verified, not the technique: a removal (or addition)
   asked once always completes, whatever the order of a printer connector restart, a front
   server restart (a deploy), a lost request, a lost answer, a repeated request and a
   reconnect; no removed printer is ever sent to; a removal never undoes a later addition of
   the same printer. In the details file, list those orderings as required tests, with fakes
   that put events in an exact order.
10. **The last four characters of the serial number rest on the server** (state bucket) and
    show in the configuration area and the printer details, to tell printers apart. Never
    the whole serial number; never the IP address on the server or the page (remove any
    place the page shows or the server stores an IP address, including "who last entered its
    IP address" if that stores the address itself; changing the IP address by typing it
    still passes through memory to the printer connector). The last four characters never go
    to Sentry. Update the table "What is kept where", the security rules paragraph, and the
    Sentry spec's lists.
11. **Warn when one printer may be on two printer connectors:** when two printers of the
    Onshape group have the same model and the same last four characters. A warning of a
    possibility on the printers' screen and at adding, never a refusal. The risk entry about
    this changes to match.
12. **No rollback is designed for.** Remove the rollback sentences; say in one line, in the
    section on the moment this ships, that a rollback is not designed for and why (early
    development, one user).
13. **The cap on printer messages counts per printer, and is checked:** a required test that
    one printer at its ceiling cuts nothing of another's, and a line in the log that lets a
    reader of the hosted log see each printer's count against the ceiling. Put the
    requirement in the spec that owns the ceiling and the test in its details file.
14. **Whether the H2S answers the question of its model** is being read from the hosted log
    by another agent. Leave that sentence as it is and list its location in your report.
15. **Backlog entries** in the plan's "Known future work", each with why it waits or what
    it needs: renaming "group" to "Onshape group" in the plan, the earlier documents,
    CLAUDE.md, the contracts and the code; two-nozzle printers; the word check refusing
    "plate" and the built sentences that still say it. Other documents link to the entries.

## Limits

- Each `-design.md` stays at or under 400 lines (`wc -l`). Move detail to its details file.
- A spec states the design as it is to be. No "used to", no "no longer", no rejected
  options, no mention of this feedback round in the body. Differences from the code as
  built stay in each spec's one section for them.
- One name per thing across all files. After the edits, search all twelve files for: a bare
  "group" outside quoted user sentences and code names; "plate" inside quoted sentences;
  "next to", "beside", "near"; "two-nozzle", "H2D", "X2D"; "rollback"; "IP address";
  "Remove is off". Fix what the search finds.
- Every cross-reference between Markdown files is a real link, and every anchor you change
  is updated wherever it is linked from (search for the old anchor).
- No time estimates, no priorities. Dates in Pacific with weekday.
- Never write a whole serial number, address, user name or other identifying value from any
  log into a file. Example names in the specs are invented and stay invented.

## When done

Run `python3 ROOT/contracts/scripts/check_no_old_name.py` and
`python3 ROOT/contracts/scripts/check_user_words.py` (from ROOT as working directory, one
plain command each) and `wc -l` on the six specs. Write
`ROOT/docs/orchestration/before-other-teams/feedback-round-2-applied.md`: for each numbered
item above, the files and sections changed, in a line or two; anything you could not apply
and why; any place where section 6 left a question the owner must answer; the outputs of the
checks. Your final message is five lines at most and points at that file.
