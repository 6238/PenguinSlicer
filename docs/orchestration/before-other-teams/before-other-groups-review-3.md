# Third review of "Before other groups use PenguinSlicer: what is left"

Reviewed Tue 2026-12-15, Pacific time, by the four lenses, as the project's owner (manager,
tech lead and product manager at once) who knows
[the plan](../../plans/penguin-slicer-plan.md) and reads
[the document](../../plans/2026-12-15-before-other-groups.md) to decide what is specified
next. The document was read once, top to bottom, as revised after the owner's decisions of
Tue 2026-12-15. It was then compared with the plan's sections "Terms" and "Known future
work", with the headings of the code brief (the four features asked for) and with the
figures of the printer brief and the Sentry brief that the findings below rest on. Below,
`doc` stands for `docs/plans/2026-12-15-before-other-groups.md`.

Only findings that would mislead or stop this reader are listed. The findings of
[the first review](before-other-groups-review.md) and
[the second review](before-other-groups-review-2.md) are not repeated.

## Lens 1: the set agrees with itself

Checked: the five decisions against every passage (every user of a group edits the
configuration; a group has its own filament profiles; other printer models are offered for
slicing and sending; Orca 2.4.2 stays; Sentry is part of this work); the counts (four
features, six designs, six specs, one choice, five briefs, three backlog entries for
several printers, two faults, two picture commands) in the short answer, the sections and
"The specs proposed"; all 25 backlog links against the entry names in the plan's "Known
future work"; the figures stated twice. Orca 2.4.2 and Sentry are stated the same way
everywhere, and "one choice" holds at lines 7, 50, 104 and 395. Findings:

- doc:30 — "there are no administrators inside a group" — line 286 says "Every user of a group is an administrator" and the plan's term "administrator" is "every user of a group", so the short answer says the opposite of the term in the same document; line 153 ("needs users who are not administrators") only reads correctly under the plan's meaning — write "every user of a group may, since every user of a group is an administrator and none has more rights than another".
- doc:55 — "The first four are the features asked for; editing a group's configuration is what two of them rest on" — the count does not hold under either order: in the short answer's order the first four designs include editing a group's configuration, which this sentence sets apart from them, and of the sections below the fourth is "Sending to other Bambu Lab models", which is not one of the four features asked for (the code brief's four are several printers on one printer connector, a printer connector that only pairs, more models, nozzles and filaments, and saved profiles); and "The six designs" has five sections, editing a group's configuration having none — write "The four features asked for are the first three sections: the first holds two of them. Editing a group's configuration, which the second and third sections rest on, has no section of its own and is described under 'More printers, nozzles and filaments, from the profiles Orca ships'. Sending to other Bambu Lab models and Sentry were added by the owner on Tue 2026-12-15."
- doc:107 — "Choosing a printer, a nozzle and filaments for a group needs the backlog entry [Edit screens for the configuration]" — left from before the decision: it reads as a dependency on unscheduled backlog work, when lines 28 and 427 make it the second of the six designs with a spec of its own, open to every user — write "Choosing a printer, a nozzle and filaments for a group is the second of the six designs, with a spec of its own: the backlog entry [Edit screens for the configuration](penguin-slicer-plan.md#known-future-work), open to every user of a group."
- doc:437 — "Outside the specs, as work of their own: every item above that links a backlog entry" — false as written: the entries for several printers (lines 64 to 67), "Edit screens for the configuration" (108), "Profiles made and edited from advanced settings" (123), "Other Bambu Lab models" (160, 305) and "Errors to Sentry" (217) are linked above and are the specs themselves, and "Nozzle options" (300) is at least partly the wider profile catalog; the owner cannot tell which backlog entries the six specs take in — write "Outside the specs, as work of their own: every item above that links a backlog entry, but for the entries the six specs take in (the three entries on several printers, 'Edit screens for the configuration', 'Nozzle options' as far as slicing for the nozzle fitted, the first half of 'Profiles made and edited from advanced settings', 'Other Bambu Lab models' and 'Errors to Sentry'); among those outside is [Making the Onshape app public](penguin-slicer-plan.md#known-future-work);".
- doc:158 — "A model in the catalog is offered for slicing and for sending" (and line 33, "Other printer models are offered for slicing and for sending") — line 209 says "A model without it cannot be sent to" and line 36 that some models' firmware needs signed commands the printer connector cannot make, so the unqualified sentence promises a send the same section rules out, and nothing says what a group with such a model is offered — at line 158 write "A model in the catalog is offered for slicing, and for sending where the model has Developer Mode; a model without it cannot be sent to, and what its users are offered is for the design to settle", and at line 33 "Other printer models are offered for slicing, and for sending where the model has Developer Mode."
- doc:302 — "That the H2S refuses a start otherwise is believed, not shown, and no document says what other models need." — left from the printer brief; lines 196 to 210 now say what other models need (Orca's release notes for the H2D and H2S, community projects for the H2C and a P2S, no official list), so the two passages disagree — write "That the H2S refuses a start otherwise is read from Bambu Lab's and Orca's notes, not shown at the printer; what other models need is known only from community projects ([Sending to other Bambu Lab models](#sending-to-other-bambu-lab-models))."
- doc:98 — "which models, both nozzle kinds (standard and High Flow) and the build plate" — the build plate is put in the wider profile catalog's reach here, while line 314 leaves "one build plate (Textured PEI)" to the backlog entry "The build plate a slice is for", which line 437 places outside the specs, and the spec's line 429 lists "Models, both nozzle kinds, filaments" with no build plate — to agree with lines 314 and 429 write "which models and both nozzle kinds (standard and High Flow); the build plate stays the backlog entry [The build plate a slice is for](penguin-slicer-plan.md#known-future-work)"; if the build plate is meant to be in the spec, add it at line 429 and remove that entry's link from line 316 instead.
- doc:397 — "Two readings lead to different designs." — left from before the decision: the two readings are no longer stated anywhere, and the next paragraph says one is decided — write "The request has two parts: what a group chooses for itself, which is decided, and what PenguinSlicer offers to every group, which is open."
- doc:263 — "PenguinSlicer in the same Sentry organisation shares all of it" — understated: the sentence before says the mirror already uses the one uptime monitor and the one scheduled-work monitor, so sharing leaves no uptime monitor, which line 239 lists as a pattern to take over and line 434 as what the spec delivers ("the monitor and the alert the service lacks") — write "PenguinSlicer in the same Sentry organisation shares the 5,000 errors and finds both monitors already used, so the uptime monitor of this design is not available there; a Sentry organisation of its own has its own allowance and its own monitors, and needs an account the owner makes."
- doc:114 — "[Orca 2.5.x is taken]" — every backlog link goes to the top of "Known future work", so the label is the only way to find the entry, and this label is not the entry's name — write "when Orca 2.5.x is taken ([Taking Orca 2.5.x](penguin-slicer-plan.md#known-future-work))".

## Lens 2: nothing is assumed beyond the declared prerequisites

Checked: each term at its first use against the page and the plan's "Terms" and backlog
("printer connector that only pairs", "DSN", "Developer Mode", "the statbotics mirror",
"believed", "calibration run", "the people who run the service"). Finding:

- doc:132 — "an own filament profile, of which G-Flex PETG is the one, is a file in the repository" — "own filament profile" is not in the plan's terms and is not defined here, and eight lines earlier (124) "A group has its own filament profiles" uses the same words for the new thing, a group's data; the owner can read the two as one — at line 132 write "a filament profile PenguinSlicer adds to Orca's (an own filament profile; G-Flex PETG is the only one) is a file in the repository", and at line 124 "A group has filament profiles it makes itself as part of this work".

## Lens 3: the facts that matter, in prose

Checked: each design for its "today" and what it must settle; the one choice for what it
is, today, options, recommendation and what is not known; each item of "What the records
leave open" and "Testing still owed" for where it lands (a spec, the one choice, a linked
backlog entry or the list outside the specs). All land but these:

- doc:290 — "A user removed from an Onshape company keeps the group until that user next signs in" — the item reaches no spec, no backlog entry and no line of the list outside the specs — add to that list "**A user removed from an Onshape company:** whether the service reads a user's companies and classrooms more often than at sign-in before the app is public."
- doc:301 — "The printer must be in LAN Only Mode with Developer Mode on" — that the H2S refuses a start otherwise is "not shown", and the item appears neither in "Testing still owed" at the H2S (line 363) nor in the list outside the specs — add to line 367, after "a send refused for the nozzle", "a start refused with Developer Mode off".

## Lens 4: each thing explained once

The document is a single main document with the plan as its prerequisite and no document
map; the plan's "Known future work" was taken as the owner of every backlog entry.

- doc:304 — "Other models ... reports that carry only what changed (P1, A1) are not merged; the idle stage, the storage folders, the loaded-source fields and the AMS kinds differ; some firmware needs signed commands." — restates lines 172 to 181 of the design's section, and points only to the backlog entry, not to the design that now takes the work — write "**Other models** are not supported today, and everything known of them is believed; sending to them is [one of the six designs](#sending-to-other-bambu-lab-models). A printer at another group is the first chance at a calibration run."

Otherwise Lens 4: pass. No passage restates a backlog entry at more than a gist.
