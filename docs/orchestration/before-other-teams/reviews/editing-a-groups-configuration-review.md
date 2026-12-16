# Adversarial review: editing a group's configuration

Reviewed Wed 2026-12-16:
[the spec](../../../specs/2026-12-15-editing-a-groups-configuration-design.md) (348 lines) and
[its details](../../../specs/2026-12-15-editing-a-groups-configuration-design-details.md)
(316 lines), against the code in this worktree, the contracts and the three sibling specs it
shares the configuration with. "Spec" below is the `-design.md` file, "details" the
`-design-details.md` file.

Severities: **must fix** before the owner reads it; **should fix**; **note**.

## Must fix

### M1. A revision is a hash of the contents, so two saves can share one revision; the history's rules assume they cannot

- Where: details 162-178 ("Exactly one entry per saved revision", "writes the entry if no
  entry ends with that revision", the save id ending in the revision), details 139-140
  (`saved_by` "of the save that made `revision`"), spec 234 (a save's identifier).
- Evidence: the marker is the contents' hash. `front/src/penguin_front/buckets.py:156`: "The
  marker is the SHA-256 of the contents"; `front/README-details.md:2712`: "The marker is the
  ETag without its quotes ... for a single-part object the MD5 of its" contents. A
  configuration saved as X, then Y, then X again has the first save's revision a second time.
  That is exactly what Put back makes (it saves an earlier document byte for byte), and what
  a user makes by hand by changing the units to inches and back.
- What breaks: (a) a Put back whose answer was lost and is repeated finds "an entry that ends
  with that revision" (the original save's) and writes no entry, so the history never shows
  the Put back; (b) `saved_by` and `saved_at` are ambiguous, and the conflict message can name
  the wrong user and a time days old; (c) "exactly one entry per saved revision" is false as
  a rule and as a test.
- Fix: identify a save by something a repeat carries and that is not the contents: a save id
  the page makes once per press of Save and sends with every try (the front server writes the
  entry under it, and a repeat finds its entry by that id). State `saved_by` as "the newest
  entry whose revision is the document's". Add the test: X, Y, X by Put back, the answer
  lost, the repeat, three entries. Reword spec 234 so a save is not identified by its
  revision.

### M2. The four-press path for a new group with another printer does not reach a plate laid out for that printer

- Where: spec 170-174, against spec 217-218 and details 86, 208.
- Evidence: the spec's own rule is "an ordered list of printer profiles (the first is the one
  a new plate starts with)", and details 208: "The plate's printer profile is
  `catalog.printers[0]`". A new group starts from the default, whose first printer profile is
  the H2S. Adding "Bambu Lab X1 Carbon 0.4 nozzle" makes it the second. After the four
  presses the plate is still laid out for the H2S.
- Fix: say what makes the added printer profile the plate's: the user also removes the H2S or
  moves the new one first (then count those presses and say which screen does it), or a rule
  the design states. This is the spec's headline case for a new group; it must be true as
  written. See M3, which bears on the same rule.

### M3. The document's shape disagrees with what the wider profile catalog and several printers designs say they need

- Where: spec 79-86 (the sections), 112-115 (Add a filament), 217-219 and details 47-92.
- Evidence, three disagreements:
  1. **A filament's profile per printer.** This spec's recipe names one printer's filament
     profile (`"filament": "Generic PETG @BBL H2S"`) and Add a filament asks for "the filament
     profile it uses on each printer profile". The wider profile catalog asks this spec for
     "a filament entry that names a filament (the alias), not one printer's filament profile"
     (`2026-12-15-wider-profile-catalog-design.md:286-287`), and identifies a catalog filament
     by its alias (265-267).
  2. **Which printer profile a plate starts with.** Here it is the first of the
     configuration's list. Several printers says "For a new plate the plate's printer is the
     printer this user last sent to in this group, and otherwise the group's first printer by
     name. A group with no printer slices for the printer profile its configuration names"
     (`2026-12-15-several-printers-design.md:56-59`), and the wider profile catalog speaks of
     "the printer profiles turned on for download" (286). So the configuration's list is the
     fallback for a group with no printer, not the plate's rule, and "a removed printer
     profile moves the plate to the first printer profile" (spec 197) may contradict a plate
     laid out for a real printer.
  3. **The sections' names.** This spec's frame has "Filaments", "Slicer profiles" and
     "Profiles made here". The wider profile catalog's screen is named "Profiles" with tabs
     "Filaments", "Printers" and "Print settings" (156-161); group profiles also speaks of
     "the Profiles screen" (205). The area would hold two things named Filaments and a
     section whose owner calls it something else.
- Fix: the frame is this spec's, so settle the section names once with the two owners and use
  them in all three; take the filament entry's shape from what the wider profile catalog
  states it needs (or record the disagreement as the one thing the specs must settle
  together, not as a fixed shape in details); restate the first printer profile as the
  fallback several printers describes. Until then the shape in details 47-92 is not buildable.

### M4. The release order that keeps a deploy harmless is a step somebody must remember, and the spec says the owner has nothing to do

- Where: spec 263-265, 305-308; details 156-158.
- Evidence: an older front server serves the default for any document of a format above its
  own (`configuration.py:305-308`: "is not a format this server reads", rule 2, then
  `_default`). Two front servers share the buckets for up to about 48 seconds at every deploy
  (`front/README-details.md:3547`). If format 2 is first written by the same release that
  first reads it, a user whose request reaches the older front server gets the default: the
  page's `settleChoice` then replaces the plate's filament by the first, shows "is no longer
  in the configuration", and writes that choice to the browser's storage. Nothing but "the
  release ... follows a deployed release that reads format 2" prevents it, and nothing holds
  anyone to that order. Putting an earlier release back after format 2 exists does the same
  to every group that has saved.
- Fix: make it mechanical or name it as a step. Cheapest: the front server writes format 2
  only when a setting says so, off in the release that brings the reading, turned on by the
  next deploy, with the front server's test of the previous release's reader named in the
  details; and the spec's "Older pages, restarts and deploys" and "What the owner must do"
  say that this work ships as two deploys and that going back past the first loses every
  saved configuration from view until it is deployed again.

## Should fix

### S1. The entry point is the owner's choice, and it is decided in the body with no options

- Where: spec 25-27, 47-62.
- Why it is the owner's: the owner's direction is "least weight on the main screen" and
  "reached by a button or a menu item". Where that button sits is the one thing every user
  sees of this work. The spec takes one answer (a gear in place of the reload glyph) and
  takes away a control at the same time.
- Evidence on the glyph today: `wizard/src/index.html:29` is a `↻` with the title "Reload the
  configuration"; `wizard/src/css/panel.css:70` draws it at `opacity: 0.35`. Its only job
  (`wizard/src/opening.js:89-97`) is to read the configuration again and the table of
  settings when the configuration names a printer the table lacks; `wizard/README.md:762`:
  "for a user who has been told that a filament or a profile was added". The gear adds no
  width, so on weight the proposal is sound. Two things are not said: whether the gear keeps
  the glyph's 35% opacity (as faint as today it will be hard to find for the one user who
  needs it; drawn stronger it is new weight), and that the mockup at version 8, the reference
  for the look, shows the reload glyph there.
- What is lost with the glyph: a read on demand while staying on a step. The new reads happen
  at a step move, on leaving the area and when the tab comes back into view (spec 182-183). A
  user on the Settings step who is told aloud "Red PLA is added" has no trigger without
  leaving the step. On the Preview and Send steps the glyph is today the way to take a newer
  configuration and slice again; under the design that user goes back a step.
- Fix: a section "The owner's choice: where configuration is reached from", with today's
  header and figures, two or three options (the gear in place of the reload glyph; an entry
  in the printer details or under the group's name; a link at the foot of the Settings step),
  what a user sees and loses under each, and the recommendation. Add one more read that costs
  nothing on screen (when the Filament or Profile menu opens, or on window focus) so that
  nothing the glyph did is lost.

### S2. A user on the Send step is not told that the configuration changed, and sends a slice made with the earlier one

- Where: spec 187-189.
- Why: "Someone else's change never throws away a plate's slice" is a trade-off a user feels
  from both sides. A user who fixed a profile (a wrong temperature, supports off) tells the
  others; a user already on the Send step prints with the profile as it was, with no sign.
  Today a newer configuration read there slices again (`wizard/README.md:1533-1535`).
- Fix: either one muted line on the result and the Send step when a newer configuration
  waits ("The configuration changed after this plate was sliced." with **Slice again**), or
  an owner's choice between keeping silently, keeping with the line, and slicing again. Also
  say what happens to a slice that is running, not finished, when the newer configuration is
  read: spec 185-189 covers "no slice yet" and "a slice exists" and leaves that case out.

### S3. The history is 100 whole documents: 25.6 MB a group, read whole to draw a list, and consulted at every step move

- Where: spec 161, 246-248; details 162-168, 137-141, 190-192.
- Evidence: each entry holds `lines` and `document` in one file (details 166-168), a document
  may be 256 kB, and 100 are kept: up to 25.6 MB for one group, where today a group holds
  256 kB. The adversary the limits name is "any signed-in stranger (a group of one)" (details
  284), for whom the bound grows a hundredfold; the spec's Limits table never states the
  product. `GET /api/configuration/history` returns the lines of every kept save, so it reads
  up to 100 files of up to 256 kB to send a few kilobytes. And every `GET
  /api/configuration?format=2`, which the page now makes at each step move, must answer
  `saved_by` and `saved_at`, which live only in a history entry: a listing and a read of a
  whole entry on the commonest request of the page. Spec 298-299 calls the read "a few
  kilobytes" and "believed cheap"; with `saved_by` that is not what the design costs.
- Also unstated: whether an `.unusable` copy counts among the 100, when it is deleted, and
  its size (a hand-placed file over 256 kB is "not read at all" today,
  `configuration.py:77`, and would be copied whole).
- Fix: keep each entry's head (who, when, lines) apart from its document, so the list and
  `saved_by` read small files; carry the saver and the time where the configuration read
  already looks (or let the page ask for them only when it builds a conflict message, which is
  the only use outside the History screen); state the bytes a group can hold in the Limits
  table and bound them (for example whole documents for the newest 20 saves, lines for 100);
  say the `.unusable` copy's size limit and that it leaves with its entry.

### S4. The front server's refusals are written for a person writing a file by hand, and the spec shows them to a user of the screens

- Where: spec 128-129 ("its sentence is a red message above Save"); details 99-109.
- Evidence: `configuration.py:209-210` builds "The configuration was not saved, because
  {why}." from texts such as "filaments[0].profiles[1].printer is not the document's printer"
  (`:376`) and "the field filaments[1].colour is missing". Rules 9 to 11 are new and can be
  met from the screens: removing the filament whose profiles are the only ones with a recipe
  for a printer profile breaks rule 11, and the spec gives no sentence for it, while it does
  for the last filament (spec 109-110).
- Fix: state that every refusal a screen can cause is prevented on the screen with its own
  sentence (list them: the last filament, the last profile of a filament, the last recipe for
  a printer profile, each limit), and that a refusal that still arrives is shown as a failure
  of PenguinSlicer with the detail under Details, not as a field path. Add the sentences for
  rules 9 to 11 to the details and to the words check.

### S5. Save again and the area when the current group changes under an open screen

- Where: spec 146-147; details 148-150.
- Evidence: in Onshape's panel the group follows the document (the wizard's phase 4, built).
  A save carries the current group in its header and `based_on` from the screen. If the group
  changes while a section screen holds an unsaved change, the save is refused as a conflict
  (the other group's revision differs), and **Save again** then "applies the user's one change
  to the configuration as it is now": the other group's. The message would also read "Alex
  Chen saved a change ... after you opened this screen" about a group the user never opened.
- Fix: the area belongs to the group it was opened for: say that a change of current group
  closes it (asking first when a change is unsaved), and that a save names the group the
  screen was opened for. One Node test.

### S6. The served format is chosen by a new query, where the contract's rule is the page's version header

- Where: details 37, 134-135, 275 ("Conforms, by `format=2`").
- Evidence: `contracts/wizard-front-server.md:345-348`: a raised format "is served only to a
  page whose `X-PenguinSlicer-Page` names a version that reads it". The details add
  `?format=2` and call that conforming. It meets the rule's purpose by another mechanism, and
  leaves two ways to say what a page reads.
- Fix: either use the page's version as the contract says, or say in "Principles the design
  touches" that the design amends that sentence of the contract to "a format the page asks
  for", with the reason (a page states what it reads, no table of versions on the server).
  The second is the simpler design; it must be named as an amendment.

### S7. A save id from the page becomes part of a file's name

- Where: details 194-197 (`GET /api/configuration/history/<save>`), 143-145 (`put_back`).
- Evidence: the entry is read at `config-history/<group>/<save id>.json`. The details give the
  id's form by example only, and no rule that the route refuses any other form. A save id
  holding a path separator would name another group's entry in the folder form of the bucket,
  and a key under another group's prefix in R2. This is the one place the design reads
  something a user supplies and uses it to find a file.
- Fix: state the id's exact form as a rule (`^[0-9]{8}T[0-9]{9}Z-[0-9a-f]{12}$` or the form M1
  leaves), refused with `front.configuration_save_unknown` before any read, for the route and
  for `put_back`; add the hostile-input test to the front server's list.

### S8. The first save freezes the whole default for that group, and the spec does not say so

- Where: spec 166-168.
- Why: "Its first save makes a copy of the default the group's own." From then on the group
  never receives a change to the built-in default: a corrected Structural profile, a filament
  added as G-Flex PETG was on Mon 2026-12-14. Changing the units to inches is enough to cause
  it. Today only a group with a hand-written file is in that position; after this work every
  group that touches anything is. A user feels this months later and cannot see why.
- Fix: say it under "A new group" and in "Risks and what is not known", with what a group
  does to pick up a later default. If the owner might want otherwise (the group's document
  holding only its differences), that is an owner's choice with its cost; at the least it is
  a stated consequence.

### S9. Put back: what it undoes outside this design's own data, and what happens on a conflict

- Where: spec 310-331.
- What is missing: Put back replaces the whole document. That also puts back or removes what
  the other designs keep in it: a group's own profiles removed since (they return) or made
  since (they go, with every configuration profile that used them), and the catalog entries.
  The confirmation says "Later changes are undone", which is true and enough for the user;
  the option table does not tell the owner that "later changes" includes other users' saved
  profiles. Nor is it said what the page does when the Put back's own save is refused because
  someone saved in between (details 196-197 send `based_on` the current revision): the same
  amber message, or a Put back applied over the newer save by Save again?
- Fix: one sentence in the choice's "What it is" on what a Put back removes; a sentence on the
  conflict (recommended: the confirmation is asked again naming the newer save). Keep the
  recommendation.

### S10. The spec is 348 lines against 200 to 300, and carries builder's detail

- Cut or move to the details: "New entities and identifiers" keeps its table but loses the
  sentence on derived identifiers (spec 236-237); "A saved configuration that cannot be used"
  (203-212) to four lines; the Limits table's "Why" column to a sentence; "A second copy"
  (252-257) into one sentence of "What is kept where"; the Filaments section's field-by-field
  wording (117-119) to the details; "Differences from the code as built" to its first four
  bullets. "format 1", "format 2" (spec 339-341) and "revision" (234) are names of the code;
  say "today's document" and "the new document".
- "The state bucket" (spec 216, 222, 255) and "the panel line" (124) are used without a
  sentence saying what they are; one clause each.

## Notes

- **N1. The 20 saves a minute.** Spec 248 gives its reason as "stops a script filling
  storage"; the 100 kept saves already bound storage. What it bounds is writes to the bucket.
  Either give that reason or drop the limit (details 284 lists three limits against one
  adversary; the cap on kept saves is the one that does the work).
- **N2. A profile's identifier unique in the whole document** "so the plate can find a profile
  that moved between filaments" (details 95-96): no screen moves a profile between filaments.
  Unique within its filament is enough; say which, with its reason.
- **N3. The log line of a save.** `configuration_edited` records changes as leaf paths by list
  index (`configuration.py:158-183`). "Place in the Filament menu" moves a filament, which
  shifts every index after it, so one reorder writes most of the document, old and new, into
  one log line. Spec 274 says "nothing new in the log"; the details add
  `configuration_history_failed`. Either log the history's lines in place of leaf paths, or
  say the line's size is accepted.
- **N4. A history entry lost at a restart.** The entry is written after the document; a front
  server stopped in between leaves a save with no entry unless the page repeats it (details
  176-178). Then `saved_by` is null and the save cannot be put back. Accepted is a fair
  answer; say it in the spec's risks.
- **N5. Names in the history have no time limit.** A group that saves twice a year keeps a
  user's name and Onshape id for decades, and a user who left the group stays named to the
  group. Spec 274-276 defers to "Removing one user's lines from the log", which is about the
  log bucket, not the state bucket. Say that the item covers the history too, or add a time
  limit beside the count.
- **N6. The conflict message names one saver.** After two other users saved, `saved_by` names
  the last only; the comparison by identifier is still right. Fine; the first sentence could
  read "and others" when more than one save lies between. Not worth a mechanism.
- **N7. Group profiles' limit differs:** details 88 proposes 0 to 50 for each list; group
  profiles says "at 40 group's filament profiles" (`2026-12-15-group-profiles-design.md:207`).
  The details defer to that design, so drop the figure here.
- **N8. Verified and right:** the save exists and no screen sends it (`opening.js` sends only
  `GET`); the constants in details 10-16; `records.FORMATS` gates the format;
  `settleChoice` keeps the choice by name; today's sentences; versions are ordered
  (`contracts/wizard-front-server.md:229-231`), so "older than the page's own" can be told;
  users already see each other's names (`sender.name`, `contracts/wizard-front-server.md:1336`);
  the log bucket keeps ninety days (`docs/architecture.md:474`); Escape does not close
  advanced settings (`wizard/README.md:1087`); the built-in default has three filaments.

## Per-lens dispositions: the standing lenses

- **Lens 1, identity and entities: findings.** The section "New entities and identifiers"
  exists and names the three. M1: a save's identifier rests on the revision, which is a
  hash of contents and repeats. N2: the profile identifier's scope. The derived identifiers
  for a hand-written document are name-derived with a stated story (kept once saved): pass.
- **Lens 2, single source of knowledge: findings.** M3: the document's shape is stated here
  and, differently, in two sibling specs. S6: two ways to say which format a page reads.
  Checked and passed: both conversions live in the front server only, the wizard never
  converts; the history's lines are derived on the server, not sent by the page.
- **Lens 3, state and caching: findings.** M1 (the history keyed by a value that repeats), M4
  (a remembered manual order of releases), S3 (the history read on the commonest request),
  N4. Checked and passed: the configuration stays in the state bucket under a conditional
  write, which is what serialises two users; the R2 behaviour it leans on is marked seen
  (details 293); the history is stated as kept beside it and is not a second home of the
  configuration.
- **Lens 4, config, secrets and environment: pass, with M4's fix adding one setting.** Checked:
  the design adds no secret and no environment value; an invalid document still fails closed
  to the default with an error line; the interval "at most once a second" for the visibility
  read is a page constant marked proposed.
- **Lens 5, layering and placement: pass, one finding.** S7: the history route builds a file
  name from a user's value with no stated form. Checked: rules in the front server, screens
  in the wizard, no check moved to the page alone (the page's own checks in S4 are in
  addition); every route is signed in and checked for the group; nothing is demanded of an
  outside system.
- **Lens 6, succession: pass.** Checked: the reload glyph, its sentence and listener are
  replaced, the documents that mention it are listed (details 311-316), the backlog entry is
  removed when built. Add to that list the contract's own passage "after the reload glyph"
  (`contracts/configuration.md:62`) and "A fixed set, until the edit screens exist" (`:113`).
- **Lens 7, vocabulary: findings.** M3 (section names against the owners' names; two things
  named Filaments). "Configuration profile" agrees with the wider profile catalog's use
  (`:26`): pass. "Recipe" is this spec's alone; the siblings must take it or it must go.
- **Lens 8, security invariants: findings, none severe.** S7 (a user's value in a file name).
  N3 and N5 (what the log line and the history hold of names, and for how long). Checked and
  passed: no serial number, address or access code has a field, and unknown fields are
  refused (rule 3, `configuration.py:283-286`); no new outbound channel; the group check is
  the only defence and it is the existing one; nothing defends against a user of the same
  group. The spec names the rule it touches (who may do what).
- **Lens 9, proportionality: findings.** N1 (the rate limit duplicates the cap), N2, and S3's
  whole documents for 100 saves where the recommendation's own case (undo a mistake) needs
  the last few. Real but not worth a mechanism: N6, and a finer merge than Save again. Costs
  the hand-off must name: the two-deploy order (M4), one new error code, a new kind of record
  in the state bucket.

Brief's own checks: no "student", "mentor" or "team" in any sentence a user reads (checked
every quoted sentence); no contraction in them; "Config: 6238 (Popcorn Penguins)" is the
group's name, not the word. Outside systems: five assumptions listed, each marked seen or
believed with what follows; the listing of 101 files is honestly marked not tried. Tests:
named at the lowest level, none on real time, no joined test, which is right; missing are
the tests named under M1, S5 and S7 and the previous release's reader under M4.

## Per-lens dispositions: the document lenses (the spec file)

- **Lens 1, the set agrees with itself: findings.**
  - `docs/specs/2026-12-15-editing-a-groups-configuration-design.md:171` — "reaches a plate laid out for it in four presses" — contradicts line 218, "the first is the one a new plate starts with" — M2.
  - `docs/specs/2026-12-15-editing-a-groups-configuration-design.md:83` — "Slicer profiles" — the owning spec names this screen "Profiles" with three tabs — M3.
  - `docs/specs/2026-12-15-editing-a-groups-configuration-design.md:248` — "stops a script filling storage" — the 100 saves of line 247 already do — N1.
  - `docs/specs/2026-12-15-editing-a-groups-configuration-design.md:274` — "nothing new in the log" — the details add a log line — say "one line when a history entry cannot be written".
- **Lens 2, nothing assumed: findings.**
  - `...-design.md:216` — "the state bucket" — never said what it is — add "the storage the front server keeps its records in".
  - `...-design.md:234` — "the configuration's revision" — used once, never defined — replace per M1.
  - `...-design.md:124` — "the panel line" — a name from the wizard's guide — say "the line at the top of the panel that reports a slow server".
- **Lens 3, the facts that matter: findings.**
  - `...-design.md:298` — "believed cheap (a few kilobytes ...)" — a conclusion whose fact is wrong once `saved_by` is counted — S3.
  - `...-design.md:246` — "about 40 kB" — a figure with no statement of how it was reckoned — one clause or move to the details.
- **Lens 4, each thing explained once: pass.** Checked: the spec designs none of the other
  specs' screens and links each; no document map exists for the six specs (the writers'
  brief holds the table of owners), which is the set's matter, not this spec's.
