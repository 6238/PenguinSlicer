# Feedback round 3: the fixes

Applied Wed 2026-12-16 to the six specs, their details files, the top document, the rulings and
one backlog entry of the plan, from
[the review of the whole set](reviews/feedback-round-3-whole-set-review.md) (W below) and
[the review of the three model changes](reviews/feedback-round-3-model-review.md) (M), with the
orchestrator's rulings A to J. Letters for files as in the reviews: E, G, C, O, S, Y, T; a
trailing "d" is the details file.

## The whole-set review

1. T "Profiles an Onshape group makes": reworded to "An Onshape group's profiles hold the filament settings and the print settings they change".
2. G Temperatures: example now Generic PETG's real range, "280 °C is outside the 220 to 270 °C …"; the note uses the profile's own range where it sets one. G's G-Flex list rewritten by ruling D: G-Flex now keeps Polymaker's range (240), id and vendor, so the reviewer's proposed sentence was not used.
3. G "One value for each nozzle flow", Save as profile, Profiles: a change is for the plate's printer profile's flow; the other flow is set in Profiles' per-flow fields (ruling C); the dialog says "Filament settings are saved for a High Flow nozzle."
4. E "What the work does" states "your Onshape group" for a name not known; E's differences and Ed list the wizard's `YOUR_GROUP`; Ed gives the one constant and its test.
5. S states table (Printing row) and "Removing a printer"/"Removing a printer connector": a form without a name for a print not sent from PenguinSlicer (ruling G); Sd says when each is used.
6. Sd results table `not_added`: "10 minutes from the press (`asked_at`, never moved by a repeat)"; ruling 16 already said so (ruling F).
7. T "What makes it hard": now says one owner's choice is left, in the Sentry spec.
8. T: each "What the design must settle" retitled "Settled in the spec", with one line under "The six designs" saying none is open; the other-models line no longer says "for the design to settle".
9. T catalog paragraph and "The search": groups add filaments and enable printer profiles for download; process profiles are not enabled one by one.
10. T: "a saved profile".
11. C main-screen tooltip, C rows table, S filament-not-fit line: "… cannot be printed on …", "PenguinSlicer cannot slice for a Bambu Lab A1 with a 0.4 mm High Flow nozzle."; C's Terms make "profile" the page's word for the Profile menu only (ruling I).
12. By ruling I, "Print settings" stays the page's one name for a process profile; advanced settings' tab "Print settings" now shows the plate's print settings, headed "Based on 0.24mm Balanced Quality" beside the Filament tab's "Based on Generic PETG" (G); the history line for a Replace is "Changed the settings of Structural." (E, Ed), apart from "Changed the print settings of … for …".
13. C Terms fix one on-screen form, always with the flow word ("0.4 mm standard nozzle" for a standard flow, a one-flow model, 0.2 mm and a flow not reported); E, S, C, Cd sentences changed to it.
14. G Profiles: the line reads the printer profile, then the printers that select it, or "For download", or the built-in default's alone; Gd gives the three forms.
15. S and C: the row names the Onshape group's filament ("Garage A1 · Not for Black PPA"), the line and tooltip name the catalog filament and say why.
16. C "Add a filament": three count forms, for Your printers, one printer profile (and no printer), All printers; Cd words updated.
17. O "When things fail" and "One reading": the steps are now "Check that LAN Only Mode and Developer Mode are on, then send again." with **How to check**; Od's code table and `upload_refused`/`start_not_shown` step changed the same way.
18. O "Fault sentences": quotes "The printer reports 0500-8061 and gives no description of it."; ruling 28 too.
19. S "When a plate's target goes": both sentences quoted whole; "No printer of this Onshape group can be sent to." quoted with its link.
20. S states table: Printing is "Can be chosen; Send off, as built".
21. S below the table: rows for a printer profile for download (and a lost one, absent) and a filament that does not fit.
22. S "Adding a printer": **Add a printer** opens a form in place under its printer connector; the form submits with **Add printer**, beside **Cancel**.
23. E "Put back": not checked by the slice service nor refused by a limit; lost marks show as anywhere; the newest save offers none; the second confirmation's words quoted. Ed matches.
24. E "The history" and Ed: PenguinSlicer's entries shown only where the change appeared, only after the group's first entry, outside the 100, never naming a group or person (ruling B).
25. E summaries table: each section's empty and odd forms.
26. G "Older pages": the page-of-before sentence dropped; it reads today's document, which holds no such profile; G's needs-from-E and Gd changed to match.
27. E "Older pages": states the 7-day rule itself; S's differences point at it.
28. S: both references to the feedback file removed.
29. Y long work: "a slice job's number of parts".
30. Y "A printer whose model is not yet seen": O's two-nozzle clause added.
31. E differences, Ed: the service's sentence becomes "Tell PenguinSlicer developers what you were doing when it happened." in every component and the contract; T says the editing spec rewords it.
32. C: "The printer does not report its nozzle flow. PenguinSlicer slices for a standard nozzle."; E: green message "Added the filament Red PLA."; G: "Low fan holds Pressure advance model, a setting PenguinSlicer no longer has."
33. E: "the Onshape group details"; Ed's test wording too.
34. Dropped the history clauses G "The owner asked for it on Tue 2026-12-15", E "The gear is decided", O's fetch date, Y's problem shortened; E's and Y's "The problem" cut to motivation. Not changed: C's "Today" column (a comparison that supports the figures) and Y's "The plan the owner reviewed says …" (the backing of the owner's choice).
35. O Terms made a list.
36. C: the research note's idea numbers removed.
37. C: says the same 109 fit each H2S printer profile (Cd's figures confirm it).
38. E: "6 profiles".
39. C: "… except when the printer is changed at the Send step: there the page never changes the filament", linked to S.
40. C risks: "and the owner is told".
41. S: the warning quoted in O's words, "may not take commands from PenguinSlicer".
42. S differences: "Today …; with this design …".
43. Y: "printer connector" in both places.
44. "Entry" kept for a history entry (and "backlog entry", the project's established name); "item" for a filament, profile or printer profile for download in E, C, S and G; the details' code-shape name "the entry of a profile" stays as a code term.
45. Nothing to change; the mockup shows "Standard" in its three senses together.
46. Y Terms define "long work" and "background work".
47. Accepted as is.
48. E Put back: "Put back undoes later changes. The History keeps them."
49. Ruling 7 and E aligned: converted at each read until the first save.

## The model review

1. Ed conversion: one rule, a filament naming an own filament profile matches the built-in default filament that replaced it by name alone, never added; tests on today's default file. E says the same in one sentence (ruling D).
2. E, Ed: PenguinSlicer's entries shown only where the change reached the group; tests for each kind reached and not reached (ruling B).
3. E Put back question and entry say "this Onshape group's changes as they were …", with "PenguinSlicer's own changes since then stay." when the default moved; Ed keeps `default_version` in the head, wizard test for both forms (ruling A).
4. G Save as profile and Gd "What a save writes": values kept as typed; Replace sets only what the plate changed; wizard test with two printer profiles whose catalog values differ (ruling C).
5. By ruling D G-Flex keeps all 29 values; G and Gd list what a user sees on each surface; the one difference (the file's filament profile name) and the wider fit go to the owner; real-Orca test compares the two G-code files.
6. G, Gd: the command refuses a name held in that place, a filament name on another catalog filament, a catalog filament or print settings not held or offered, and a file breaking the default's rules, each with its sentence (ruling E).
7. Gd tests: under an existing and a new filament, the written file checked, each printer profile the source slices for and one it does not, every refusal.
8. G checks and Gd: every built-in default profile checked in the fast suite on every printer profile its catalog filament fits, and sliced once in the real-Orca suite; G risks say G-Flex is untried beyond the H2S (ruling E).
9. E rule "Two items of one name", Ed "Names in one place" with tests for the three orders.
10. E and Ed: a dropped item also stays where it would leave no filament or a filament with no profile.
11. Ed conversion compares with today's format 1 default file; test against a moved default.
12. Ed: `order`/`profile_order` only once a user moved an item; changed fields at the grain of one setting and one printer profile; E rule and risk reworded.
13. E Put back and Ed: not checked, not limit-refused, with a test.
14. Ed: the wizard edits the differences by id, now the rule, with the test.
15. Ed identifiers and rule 7: the built-in default's ids begin with `d` and are never 8 characters; page and conversion make 8; tests.
16. E and Ed: the page ignores a configuration answer from an older front server; wizard test.
17. Ed: `default_version` derived from `changes`, recomputed by a test.
18. E Saving, Ed, Gd: an added filament (empty profile) is not sent to the check; front server test.
19. G Settings step: one grey line when the chosen profile sets a value for the other flow only; one-variant case stated; "prints as typed on every printer profile of its flow".
20. G: the fan fact stated from the source and the risk dropped; the example note uses a temperature profile ("Warm"); Gd names the source's list.
21. Gd: the page's submit carries the configuration's two ids, the front server reads the names from the merged configuration; front server test.
22. Gd and Ed: the configuration's identifiers renamed `config_filament_id` and `config_profile_id`.
23. Resolved by ruling D: G-Flex keeps `PMPE20`, so the Send step and printer delivery's guide are unchanged; the plan's backlog entry, which said otherwise, corrected.
24. Cd: the own filament profile is in `not_offered` from the first release, counted nowhere, with a test; C differences say so.
25. Gd, Ed, Cd: the own filament profile leaves in the release after the read is retired, never the same.
26. Ed: one sentence that an item re-added under a new id shows again. The rest needed no change.
27. Ed: dated with no time, placed before that day's heads; outside the 100; not shown before a group's first entry.
28. C Terms: "no longer offered" covers both causes, same meaning to a user; C below the table gives the line for a dropped filament or profile.
29. Ed: the built-in default holds no printer profile for download.
30. Ed and Gd: a plain string for a per-flow setting is refused (rule 10), with a test.
31. G G-Flex list says what the printer's screen shows and what is not seen.
32. Gd: the report reads slice lines from two hours before the span.
33. Ed: PETG's colour is the built `#3a7bd5`; Gd: whoever runs the copy command reads the name and purpose first.

## The mockup table, row by row

| Screen or element | Now specified in |
|---|---|
| The gear | E "The configuration button" (inside the area the second line stays without the gear; weight left to the mockup round) |
| The area: header and list | E "The configuration area" (section screens titled by section; summaries with empty and odd forms); fallback name in E "What the work does" |
| Confirmations and leaving | E "The configuration area": shown in place of the screen's buttons |
| Printers section, the list | S "The printers' screen" (no connector yet; "Paired by …"; the printer's one line is C's printer profile line; state in the printer choice's words; unsupported printer's look; no Save, also E "Saving") |
| Pairing a printer connector | S "Adding a printer connector" (form in place, Pair and Cancel, wrong-code sentence; name taken and too many in Sd) |
| Adding a printer | S "Adding a printer" (both buttons, the form's place, the offline outcome, the unsupported "Added" whole) |
| Renaming; changing access code or IP address | S, after the outcomes table (Save/Cancel, taken-name line under the field, Change/Cancel with the built results) |
| Removing a printer | S "Removing a printer" (form without a sender, the removed message) |
| Removing a printer connector | S "Removing a printer connector" (Remove and Cancel, the removed message) |
| A printer not supported | S states table quotes O's lines; S printers' screen gives its look; C rows; S "Added" outcome |
| Printer profiles for download | C "In the configuration area" (menu "Model", form in place, Add and Cancel, Remove's question, one name form) |
| Filaments section | E "The Filaments section" (colour chooser, Save, C's lines under the name) |
| Add a filament | C "In the configuration area" (Cancel, Add off with nothing ticked, no result, three counts, a row fitting none, a printer profile for download) |
| Profiles section | G "The Profiles section" (a profile's screen with one Save per change, the line's three forms, per-flow fields, Drop this setting beside its line, the foot line) |
| Making and editing a profile's settings | G "Advanced settings" (flow line, range example, both tabs' first lines, "Also set by", the failure state quoted) |
| Save as profile | G "Save as profile" (flow line, "Saving…" during the check, conflict message above the buttons; service's words quoted in G) |
| Uploaded files | E summaries table (menu "Units"; saved message in the history's words) |
| History | E "The history" (Put back at the end of the muted line, absent on the newest, PenguinSlicer's and printers' entries; second confirmation; unusable line; "No changes yet") |
| Save conflict | E "When another user saved first" (both buttons for each case); G for the dialog |
| An unusable saved configuration | E (Details named as folded) |
| Printer choice at the Send step | S states table and the paragraph under it (Send off while printing; download items; filament not fitting; no printer; nozzle form; the four amber lines quoted) |
| Layout step's line of figures | S "Which printer a plate starts on" (download form, one item, after a slice, where the redraw sentence shows, both sentences whole) |
| Printer-status icon | S "The printer-status icon" (no supported printer reads as built) |
| Printer details with several printers | S "The printer-status icon" (a list of one; an opened row holds the built troubleshooting and last ending) |
| Main-screen lines from the catalog | C "On the main screen" (tooltip words, the group's filament name) |

## Decisions the owner did not make

Put to the owner:

1. **G-Flex PETG fits every printer profile Generic PETG fits**, where the code as built fits only the H2S's 0.4 and 0.6 mm nozzles; untried beyond the H2S (G). Alternative: limit it to the H2S.
2. **G-Flex PETG's sliced file names its filament profile "Generic PETG @BBL H2S"** where it named "Polymaker G-Flex PETG @BBL H2S"; material PETG and id PMPE20 unchanged, so the Send step is as built; whether the printer's screen shows that name is not seen (G).
3. **The service's sentence for a failure of the service is reworded** to "Tell PenguinSlicer developers what you were doing when it happened.", a change to the contract's fixed words (E).
4. **"Print settings"** names both the advanced-settings tab and the process profile chosen in Profiles, the tab showing the plate's print settings ("Based on 0.24mm Balanced Quality"); to judge in the mockup (G).
5. **"Printer type"** as the page's noun for a printer profile ("Add a printer type for download") (C).

Safe as defaults:

6. G-Flex PETG keeps all 29 of its values (id, vendor, range included); a built-in default profile may set settings the page does not offer, accepted at a slice only with the default's value (G, ruling D).
7. A field an Onshape group changes is one setting, one printer profile's print settings, a name or a colour; menu order kept only once moved (E).
8. Two items of one name: the one holding the group's differences shows; if both do, the default's reads "Tough (PenguinSlicer)" (E).
9. PenguinSlicer's history entries: only where the change appeared, only after the group's first entry, outside the 100 (E, ruling B).
10. Put back: not checked, not refused by a limit, none on the newest save (E).
11. Profiles: a profile's screen saving one change at a time, per-flow fields for each flow the group's printers hold, a Settings-step line when a value holds for the other flow only (G, ruling C).
12. Forms and confirmations open in place; the filament's colour uses the browser's chooser (E, S, C).
13. The built-in default's ids reserved by form; a page ignores an older front server's answer during a deploy (Ed).
14. The own filament profile leaves one release after the read for pages of before; meanwhile not offered (Gd, Cd).
15. The configuration of today converts against today's default file, its G-Flex PETG matched by name (E, Ed).

Grouped, all safe: the wording of the new sentences (summaries' empty forms, the count line's three forms, "No printer connector is paired yet.", "Paired by Alex Chen on Tue Dec 15", the removed messages, "No filament matches. Change the search or the menus.", the Settings-step flow line, "Also set by Standard"); and the earlier editor's decisions the review marked safe (the header always naming the Onshape group, limits counted on what a user sees, all 100 entries keeping their differences, standard values on a High Flow nozzle with the owner told if the slice disproves it, "Automatic: …", the guide page's name and links, the LAN Only Mode and Developer Mode sentence, the shortened connector-removal question).

The one owner's choice in the specs stays the Sentry spec's: one Sentry project or two.

## Checks

```
$ python3 contracts/scripts/check_no_old_name.py
ok
$ python3 contracts/scripts/check_user_words.py
ok
$ wc -l docs/specs/2026-12-15-*-design.md
   399 docs/specs/2026-12-15-editing-a-groups-configuration-design.md
   379 docs/specs/2026-12-15-group-profiles-design.md
   369 docs/specs/2026-12-15-other-bambu-models-design.md
   400 docs/specs/2026-12-15-sentry-design.md
   400 docs/specs/2026-12-15-several-printers-design.md
   370 docs/specs/2026-12-15-wider-profile-catalog-design.md
  2317 total
```

Every link and anchor of the six specs, their details, the top document and the rulings
resolves (checked with a script after the edits).
