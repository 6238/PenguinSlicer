# Feedback round 3: review of the whole set

Reviewed Wed 2026-12-16: the six specs `docs/specs/2026-12-15-*-design.md` and the top document
`docs/plans/2026-12-15-before-other-groups.md`, after the editor applied section 7 to the end of
[owner-feedback.md](../owner-feedback.md). Checked against that file (all of it),
[the editor's account](../feedback-round-3-applied.md), [the rulings](../rulings-after-review.md)
and the "Rules" of the error report's contract. Details files were opened only to settle a
disagreement. Nothing but this file was edited.

Letters: E editing an Onshape group's configuration, G Onshape group profiles, C wider profile
catalog, O other Bambu Lab models, S several printers, Y Sentry, T the top document. "E:82" is
line 82 of E's spec.

**Counts:** 6 must-fix, 27 should-fix, 16 notes. The table for the mockup builder has 25 rows.

**What holds.** The editor's searches are confirmed: no "configuration profile", no "the people
who run", no "this group" or "the group" inside a quoted sentence of the specs (but finding 4),
"owner's choice" only for Sentry's, no IP address or whole serial number on the page, no
distance word, no "plate" in a sentence this work adds (the plate-clear line and E:259 are the
two built ones ruling 20 allows), unsupported printers absent from the main screens, two-nozzle
printers left out, removal at any time, Put back with 100 entries, the muted line in one form
(E:82), each spec at or under 400 lines (399, 351, 364, 400, 400, 354). Every link and anchor
of the seven documents resolves (the plan's `#plate-in-the-users-words` is an `<a id>`, which
exists). No contraction, no "student" or "mentor" in a quoted sentence.

## Must fix

1. **T:240-241** — "An Onshape group makes filament profiles for itself as part of this work
   (the owner, Tue 2026-12-15), and process profiles too." — This is the separately named
   filament profile the owner removed ("go with my version"), and "process profiles too"
   confuses a profile with a process profile: an Onshape group makes profiles, never process
   profiles. — Reword to: "An Onshape group's profiles hold the filament settings and the print
   settings they change (the owner, Wed 2026-12-16)."
2. **G:92-93 against G:233 and G's details 193-194** — "260 °C is outside the 220 to 240 °C
   that Generic PETG recommends." and "its recommended range ending at 240 °C" — The details
   say Generic PETG's range ends at 270 °C and that 240 is Polymaker's, which G-Flex PETG no
   longer carries; so the example sentence shows a figure that cannot occur, and G:232-233
   ("What stays Generic PETG's: ... Polymaker's filament id, its vendor name and its recommended
   range ending at 240 °C") reads as if Polymaker's values stay when they are the ones lost. —
   Give the example Generic PETG's real range, and rewrite G:232-234 as "G-Flex PETG takes
   Generic PETG's filament id, vendor name and recommended range (to 270 °C); Polymaker's own
   (240 °C) are not kept."
3. **G:83-89** — "A profile's change to one holds for the flow the plate was sliced for; the
   other flow keeps the catalog filament's value." — The design never says how a user gives the
   other nozzle flow its value, and "sliced for" is wrong at Save as profile, where nothing may
   be sliced yet. An Onshape group that saves "PETG at 240 °C" from a High Flow plate prints the
   catalog's temperature on its standard-nozzle printer, with only a line under the setting. —
   State the flow as "the nozzle flow of the plate's printer profile", say that the other
   flow's value is set by opening a plate for a printer with that flow and using Replace, and
   say what the Save as profile dialog tells the user about the flow it saves for.
4. **E:397-399 with E's details 37-43** — "the relay's (...), the front server's (...) and the
   printer connector's; the details list each." — The list of built sentences misses the
   wizard's own `YOUR_GROUP = 'your group'` (`wizard/src/printer-sentences.js:101`), which makes
   "Everyone in your group can now send to it." when the Onshape group's name is not known. The
   new sentences that name the Onshape group (E:82, E:130, E:269, G:139, G:263, S:212, S:222)
   say nowhere what they read in that case. — Add the wizard's fallback to the list as "your
   Onshape group", and state once in E that every sentence naming the Onshape group uses it when
   no name is known.
5. **S:223 and S:245, S:92** — "Alex Chen's print on it keeps printing, but PenguinSlicer stops
   following it." and the row "Shop H2S · Printing 61%, Alex Chen" — A print started at the
   printer, not from PenguinSlicer, has no sender, so the sentences use a value not known in
   that case (the contract's rule "only what the code knows"). — Give the form without a name
   for both ("The print on it keeps printing, ...", "Shop H2S · Printing 61%") and say when each
   is used.
6. **S:283-284 against S's details 277 and ruling 16** — "when nobody completes it within 10
   minutes of the press" — The details say "10 minutes since the last press or repeat"; the
   ruling and the spec say the 10 minutes run from the press. The two give different results for
   a page that keeps repeating. — Make the details say "from the press", as the ruling fixes.

## Should fix

7. **T:70-71** — "No choice is left for the owner before the specs are written." — Out of date:
   the specs are written and T:546 says one choice is left. — Replace with T:546's statement.
8. **T:169-171, 188-191, 212-234, 253-269, 292-303, 382-410, and T:279-280** — "What the design
   must settle: ..." and "what its users are offered is for the design to settle" — Every list
   is settled in a spec, yet each still reads as open questions; T:115 says so once, far above.
   A reader who was not there takes them as undecided. — Under each heading, replace the list
   by one sentence of what the spec decided with a link, or retitle each "Settled in the spec".
9. **T:198-200 and T:221** — "searching the catalog and enabling or disabling entries for an
   Onshape group must be efficient"; "Every user of an Onshape group enables or disables entries
   for the Onshape group from that list." — Process profiles are no longer enabled one by one
   (option A); only filaments are added and printer profiles enabled for download. — Say so.
10. **T:246** — "so a saved process profile fits the configuration as it is" — "saved process
    profile" for what the set calls a profile. — "a saved profile".
11. **C:175-177, C:254, S:135-136** — "Bambu PPA-CF has no profile for a Bambu Lab A1 mini with
    a 0.4 mm standard nozzle."; "PenguinSlicer has no profile for a Bambu Lab A1 with a 0.4 mm
    High Flow nozzle." — On the page "profile" is the entry of the Profile menu; here it means a
    filament profile and a printer profile. One page word for three things. — Reword without the
    word: "Bambu PPA-CF cannot be printed on a Bambu Lab A1 mini with a 0.4 mm nozzle.",
    "PenguinSlicer cannot slice for a Bambu Lab A1 with a 0.4 mm High Flow nozzle."
12. **G:44, G:71 against G:159, E:95, E:206, C:32** — the tab "Print settings" holds single
    settings; the Profiles row's "Print settings" is a menu of process profiles; the history
    line "Changed the print settings of Structural for ..." means the process profile. — One
    page word for a set of values a profile changes and for Orca's process profile. — Keep
    "Print settings" for the tab, and give the process profile a page name of its own in the
    Profiles row, the history line and the lost line (for example "Base print settings"); the
    owner should see the pair in the mockup.
13. **S:80, E:207, E:262, S:126 against C:24, C:133, C:176, C:194** — "Bambu Lab X1 Carbon, 0.4
    mm nozzle" beside "0.4 mm standard nozzle" and "Bambu Lab P1S, 0.4 mm nozzle. Nozzle flow
    not reported" — A standard-flow printer profile is shown in two forms, and the short form
    is also the form for a flow not reported. — Fix one on-screen form in C's Terms for each of
    standard, High Flow, a model with one flow only, and flow not reported, and use it in every
    quoted sentence.
14. **G:160 against C:24 and C:191** — "named as the catalog names it ("Shop H2S · Bambu Lab
    H2S, 0.6 mm High Flow nozzle")" — The catalog names a printer profile without a printer's
    name. G does not say what the line reads when two printers select one printer profile, or
    for a printer profile for download, or with no printer at all. — Give the three forms.
15. **S:134 and C:176 against G and E** — "Garage A1 · Not for Bambu PPA-CF" — The row names the
    catalog filament; the user chose a filament by the Onshape group's name ("Black PPA"). — Say
    which name each of the two sentences shows, and use the Onshape group's name in the row.
16. **C:208** — "109 filaments fit your printers." — Wrong for an Onshape group with no printer
    (it slices for a printer profile for download or the built-in default's), a value not true
    in that case. — Give that case's words ("109 filaments fit a Bambu Lab H2S, 0.6 mm High Flow
    nozzle.") and the count line when the Printer menu reads All printers.
17. **O:258 and O:220** — "The steps add the Developer Mode switches at that family's place." —
    Page text giving where a switch is on each family's screen is what the owner moved to a
    guide page; O:166 already uses the link "How to check" for the same thing. — Replace the
    steps by that link, and quote the words.
18. **O:187-189** — "A code with no sentence ... shows today's sentence with the code" — The
    sentence is not quoted, so neither the owner nor a mockup builder can read it. — Quote it.
19. **S:69-74** — "(or "PenguinSlicer cannot send to Garage H2S with the nozzle it now reports.
    ...")" and "With no supported printer the icon and the Send step read as with no printer" —
    One sentence is cut with "...", the other state's words are only in the details ("No printer
    of this Onshape group can be sent to."). — Quote both whole in the spec.
20. **S:92** — the Printing row says "Can be chosen" and gives a line, never whether Send is on.
    S:142 says Send is off only for Not connected. — Say Send is off while the chosen printer
    prints, and what the button reads.
21. **S:89-99 against C:237 and S:133-136** — "one table" of states leaves out a printer profile
    for download (its row, a lost one that "cannot be chosen"), and the row for a filament that
    does not fit. — Add the three rows, or say below the table where they are.
22. **S:185 against S:213-214** — the button "**Add a printer**" and "press Add printer again" —
    Two labels and no statement of which opens the form and which submits it; the form's place
    (in the row, or a screen of its own) is not said. — Name both buttons and the form's place.
23. **E:217-226** — Put back restores profiles with changed settings, and E:148 says such a save
    is checked by the slice service first; Put back says neither whether it is checked nor what
    a user reads when the restored differences name an entry the catalog has lost or a setting
    a newer Orca dropped. It also does not say whether the newest entry offers Put back, nor
    give the words of the second confirmation ("naming the newer save"). — State each.
24. **E:211-213 and E:297-298** — "in every Onshape group's history" — Not said: whether
    PenguinSlicer's entries count toward the 100; whether an Onshape group made after the date
    sees them; whether one shows where the added entry is left out (E:192) or was removed. — Say
    they are shown outside the 100, from the Onshape group's first save or first entry on, and
    what the line reads when the entry is left out.
25. **E:97** — the History row's summary "Last saved by Alex Chen, 4:32 pm" — No words for an
    Onshape group that never saved, or whose newest entry is a printer change or
    PenguinSlicer's. The other four summaries have no empty form either (no printer, one
    profile). — Give each section's summary for its empty and its odd cases.
26. **G:278-281 against E:332-333** — "leaves out of its Profile menu every profile that changes
    filament settings" against "A page loaded before the deploy is served today's document the
    same way" — An older page cannot leave anything out by itself, and under E it only ever
    reads today's document, which holds no such profile. G:326 asks E for a behaviour E does not
    state. — Decide which: E says the front server leaves such profiles out of the document it
    serves an older page, or G drops the sentence.
27. **E:334-335** — "the rule the several printers design uses" — S's spec states no 7-day rule
    (only S's details 685 and S:400 "the retirement of the route kept for pages of before"). —
    State the rule in one sentence in S, or link S's details from E.
28. **S:5-6 and S:324-327** — "on the owner's direction ([the owner's feedback](...), section
    1)"; "(section 4 of the owner's feedback, ...)" — A design's body cites the feedback file. —
    Drop both references; keep "by the owner's decision".
29. **Y:144** — "a slice job's parts" in the start line — Reads as part names, which Y:44 says
    never reach Sentry; the details say `parts` (count). — "the number of parts".
30. **Y:98-100** — "so the owner is mailed once for each such model: a calibration run is
    waiting" — For a two-nozzle model no calibration run is planned (O:236-238, ruling 14). —
    Add O's clause.
31. **T:493-494** — "calls them "the PenguinSlicer team"" — The service's built sentence, which
    E:150, G:81 and G:254 reuse as "the service's words", says "team", against the owner's
    "PenguinSlicer developers, in every sentence a user reads" and the contract's ban on "team".
    No spec lists it for rewording. — Add it to E's list of built sentences reworded, or to the
    backlog entry, and say which in T.
32. **C:194, E:139, G:260** — "Nozzle flow not reported: sliced for a standard nozzle.";
    "Saved: Added the filament Red PLA."; "Low fan holds a setting PenguinSlicer no longer has:
    Pressure advance model." — A colon glues two clauses, which the contract's rule forbids, and
    C:194 names no actor. — "The printer does not report its nozzle flow. PenguinSlicer slices
    for a standard nozzle."; "Added the filament Red PLA."; "... no longer has the setting
    Pressure advance model."
33. **E:71 and E's "group details"** — "the name stays the button for the group details" — The
    one place the specs' prose says "group" alone for a thing on the page. — "the Onshape group
    details", and the backlog entry keeps the code name.

## Notes

34. **E:10-20, G:13-20, C:45-55, O:41-49, S:31-37, Y:24-31; C:275-281; E:265; G:7 ("The owner
    asked for it on Tue 2026-12-15"); E:65 ("The gear is decided"); O:98-99; Y:345-346** — Each
    spec describes the code as built in "The problem" as well as in its one differences section,
    and a few sentences tell the history of a decision. — Accept "The problem" as motivation or
    cut each to two sentences; drop the history clauses.
35. **O:13-39** — the Terms are one paragraph of 27 lines with fourteen terms. — Make it a list.
36. **C:197, C:204** — "the research note's idea 5", "the note's ideas 1 to 4" — numbers that
    mean something only to who read the note. — Name the ideas or drop the numbers.
37. **C:76 against C:208** — "109 fit some H2S printer profile" and "109 filaments fit your
    printers. (one H2S on the 0.6 mm High Flow nozzle)" — The same figure for two different
    sets. — Confirm the second from the count, or say they coincide.
38. **E:95 against the built-in default** — the example summary "7 profiles" beside the example
    "PETG, PLA, G-Flex PETG", whose built-in default holds six (C:139). — Use 6.
39. **C:180-182** — "moves by the editing design's rule for a removed filament, but on a change
    of printer at the Send step, where nothing changes." — Hard to parse. — "... except when the
    printer is changed at the Send step: there the page never changes the filament (S)."
40. **C:329-331** — "If the slice shows Orca does not, such a filament is not offered on a High
    Flow nozzle." — A fallback that undoes the owner's option B. Fine as a risk; say that the
    owner is told if it happens.
41. **S:151** — "the amber warning that a printer takes commands only from Bambu Lab's apps" —
    O's sentence says "may not take commands from PenguinSlicer". — Use O's words.
42. **S:391-399** — "it asks nothing and holds a list", "it keys by printer" — before and after
    in one sentence with one pronoun. — "Today ...; with this design ...".
43. **Y:62, Y:256** — "a paired connector", "nothing the connector sends" — bare "connector"
    against ruling 22. — "printer connector".
44. **"Entry"** names a history entry (E:57), an entry of the configuration or the built-in
    default (E:181), an entry of the printer choice (S:78) and an entry of the profile catalog
    (C:42). — Keep "entry" for the history; "item" or the thing's own name elsewhere.
45. **"Standard"** on one screen is a profile ("Standard"), a nozzle flow ("Flow: Standard") and
    a process profile ("0.20mm Standard"). — Nothing to change in Orca's names; the mockup should
    show the three together so the owner can judge.
46. **Y "long work" and "background work"** — the sweep is both (Y:140, Y:225); T uses
    "background work" for all. — Define the two once in Y's Terms.
47. **C:253-255, O:140** — "PenguinSlicer cannot slice for a Bambu Lab H2C." — What was seen, no
    what to do. Acceptable where nothing can be done; O:141 shows the better form.
48. **E:218-220** — "Later changes are undone, and the History keeps them." — a passive that
    hides the actor. — "Put back undoes later changes. The History keeps them."
49. **Ruling 7 against E:323** — "becomes differences at the deploy" against "when the new front
    server first reads it" (in memory until the first save). — Align the ruling.

**Sentences longer than two short sentences.** No single quoted message exceeds two sentences.
Four places stack more on one screen: the Added message with the first-prints line (S:212 with
O:149, four sentences, six with the two-connector warning of S:191-193); the four amber lines of
a printer not connected (S:142-145, built); the removal question for a printer connector with a
line for each print going (S:242-246); the steps for adding a printer connector (S:196-198). The
longest single sentences: C:135-137 (25 words), C:132-133 (21 words).

## For the mockup builder: what the specs give and what is missing

| Screen or element | What the specs give | What is missing, ambiguous or told two ways |
|---|---|---|
| The gear | E:63-73: after "Config: 6238 (Popcorn Penguins)" on the header's second line, muted grey, small; on all five steps; tooltip "Configuration"; name cut with "…" at 320 px | How strongly it is drawn (left to the mockup); whether the gear and the "Config:" line show inside the area's header |
| The configuration area: header and list | E:80-104: "PenguinSlicer" line with the icon, title "Configuration", "Shared by everyone in 6238 (Popcorn Penguins)."; five white card rows with name, muted summary, chevron; "Close configuration" at the bottom | Summaries for empty and odd cases (finding 25); the header and title of a section screen; the muted line when the name is not known (finding 4) |
| Confirmations and leaving | E:106-108: two buttons, action then "Cancel"; "Leave without saving your change to Red PLA?" | Whether a confirmation is a dialog or in place |
| Printers section, the list | S:179-194: connectors with printers under them; connector row (name, "Online" or "Offline since 9:12 am", "a Windows computer", who paired and when, three buttons); printer row (name, model and nozzle, "Serial number ending 7Q2X", state, four buttons); amber two-connector line; C:190-199 the profile line and "For download" | No words for no printer connector yet; the form of "who paired it and when"; "model and nozzle as reported" and C's printer profile line look like the same line twice; the state words of a printer on this screen; how a printer that is not supported looks beside its line; the screen has no Save (E:136 says every section screen has one) |
| Pairing a printer connector | S:196-201: two numbered steps, link "How to start it.", fields "Pairing code" and "Name", "Pair", the paired sentence | Every failure (wrong code, name taken, too many) is in the details only; where the form opens |
| Adding a printer | S:203-215, O:112-125: four fields, O's sentence and link above, link "Where to find these on the printer's screen" beside, "connecting" line, three outcomes | The two button labels (finding 22); the printer connector offline ("Start it, then press Add printer again." is in the details); "the other outcomes are in the details" |
| Renaming a printer or printer connector; changing the access code or IP address | S:217-219: "opens the name in place"; "one field each" | The button that confirms, the words on success and failure, the taken-name line's place (S:271 gives its words) |
| Removing a printer | S:221-240: the question in two forms, "Remove" and "Cancel", three endings on the print card, the stop sentence, the refused send | The form with no sender's name (finding 5) |
| Removing a printer connector | S:242-251: the question, a line for each print going | The buttons are only implied by E:106; what the page shows once removed |
| A printer not supported | S:106-111, O:135-141, C:251-256: absent from main screens; five lines | Only one of C's three lines is quoted in S; its look on the printers' screen; "Added" for such a printer (S:212 "its line in place of the second sentence") is not shown as a whole |
| Printer profiles for download | C:195-201: under "For download", each with "Remove", button "Add a printer profile for download", then the model, "Nozzle", "Flow", "Add" | The label of the model menu; dialog or screen; Remove's question; the row's form (finding 13) |
| Filaments section | E:117-132: list rows (colour square, name, catalog filament in grey); a filament's screen (Name, Colour, Place, profiles with "Change its profiles in Profiles"); Remove's question; C:235 the two lost lines; C:148 the High Flow line | The Colour control; E does not mention C's "Standard nozzle values on a High Flow nozzle." or the lost lines on its rows; "Save" on the filament's screen is implied only |
| Add a filament (catalog search) | C:203-222: count line, search box with placeholder, three menus with their first items, row content, "In use as Black PETG", "Not for Garage A1 (0.4 mm nozzle).", "Add" | No way back or Cancel; "Add" with nothing ticked; no result found; the count for All printers and for no printer (finding 16); a row that fits none of the Onshape group's printers; "Not for ..." for a printer profile for download |
| Profiles section | G:149-179: filaments with profiles under them; row with name, purpose, "Rename", "Remove", what it changes, "Print settings" lines with a menu, "Automatic: 0.24mm Balanced Quality"; C:226 the slowed line; lost and no longer offered lines; "Drop this setting" | The line's name (finding 14); how Rename edits two fields; one Save for a screen of many menus against E's "one change, one save"; where "Drop this setting" sits; no profile can be made here (only Save as profile and Add a filament make one), which the screen should say or not |
| Making and editing a profile's settings | G:67-97, G:99-117: the two tabs with counts, "Based on Generic PETG", the outside-range note, the refusal as typed, "Printer's value" and "Print settings' value" | The flow line "Low fan changes this for the High Flow nozzle only." has no stated place for a plate with unsaved changes; the range example's figures (finding 2); the failure state shows "the service's two sentences" unquoted |
| Save as profile | G:122-147: the dialog's two choices, two fields with limits, "Save" and "Cancel", the taken-name line, the two saved sentences, the conflict behaviour | Which nozzle flow is saved (finding 3); the dialog while the slice service checks; the service's words unquoted |
| Uploaded files | E:96: one menu, Millimetres or Inches, and Save; summary "Read in millimetres" | The menu's label; the saved message's line |
| History | E:204-226: muted line "Alex Chen · Tue Dec 15, 4:32 pm", one line a change, PenguinSlicer's entries "PenguinSlicer · Mon Dec 14", printer entries, Put back's question and its entry | Where Put back sits on an entry; entries without it (printers, PenguinSlicer) and whether the newest has it; the second confirmation's words; an entry that kept an unusable file (E:271); findings 23 and 24 |
| Save conflict | E:154-171: amber message above Save, three cases with both sentences, "Save again", "Leave without saving", "Back to configuration" | The buttons of the second case are implied; how it shows in G's dialog |
| An unusable saved configuration | E:265-271: amber message at the top of the list, both sentences, Details | Nothing |
| Printer choice at the Send step | S:76-99, S:113-156: the row "Printer", menu or plain text, "For download" group, the states table with rows and lines, the blue line and link, the three change cases with buttons, "Go back to Shop H2S", the order of lines, "Send to Garage H2S" | Send while the printer prints (finding 20); rows for download entries and a filament that does not fit (finding 21); the row with no printer and none for download; the nozzle form (finding 13); the lines "how long the sliced file is kept" and the amber four are built and unquoted but for two |
| Layout step's line of figures | S:62-66: "Shop H2S: 340 × 320 mm, up to 340 mm tall, 12 mm apart", the name a small menu with the choice's entries and states; the two redraw sentences | The line for a printer profile for download and for the built-in default's; one entry (menu or text); the menu after a slice ("the Send step changes it"); where the redraw sentence shows; the cut sentence (finding 19) |
| Printer-status icon | S:158-170: one glyph, dot and word; four rules with words and colours; the badge | No supported printer (in the details only); the words with no printer at all are built and unquoted |
| Printer details with several printers | S:171-175: a row for each supported printer (dot, word, one line, badge); a row opens under "Bambu Lab H2S, 0.6 mm High Flow nozzle · Printer connector: Shop · Serial number ending 7Q2X"; link "Printers" | What an opened row holds beyond that line (the built troubleshooting and last ending, by reference); whether one printer shows as a list of one |
| Main-screen lines from the catalog | C:129-137 the fallback line in two forms; C:175-179 the greyed filament, its tooltip and "None of this Onshape group's filaments fits Shop H2S. ..."; E:250 "The configuration changed after these parts were sliced." with "Slice again" | Finding 11 and 15 on the tooltip's words |

## Decisions the editor made that the owner did not

| Decision | Where | Mark |
|---|---|---|
| G-Flex PETG takes Generic PETG's material, filament id, vendor and recommended range; the Send step prefers a spool reported as Generic PETG; it fits every printer profile Generic PETG fits; settings the classification does not offer are Generic PETG's | G:215-234 | **Put to the owner**: it changes how a built, never printed filament slices and what is preselected; after finding 2 is fixed |
| A field an Onshape group changed replaces the built-in default's field whole and no longer follows it (a profile with one changed setting never receives PenguinSlicer's later changes to that profile) | E:184-186, E:370 | **Put to the owner**: it bounds the concern that led to differences; the risk is stated |
| A profile's filament change is kept for one nozzle flow, the plate's; the other flow keeps the catalog's value | G:83-89 | **Put to the owner** with finding 3: decided as "one value for each nozzle flow", but what a user must do for the second flow was not shown |
| The service's sentence saying "the PenguinSlicer team" is left as built | T:494 | **Put to the owner** (finding 31) |
| "Print settings" as the page's name for both the tab of single settings and the process profile | G:71, G:159 | **Put to the owner** in the mockup (finding 12) |
| The header names the Onshape group always; "Config: PenguinSlicer default" goes | E:66, E:386 | Safe as a default |
| PenguinSlicer's history entries come from a list kept with the built-in default, merged by date, never put back | E:211, E:226 | Safe as a default, with finding 24 answered |
| An entry the built-in default drops stays for Onshape groups whose differences use it | E:187 | Safe as a default |
| A built-in default entry is left out where an Onshape group's own entry holds its name | E:192 | Safe as a default |
| Limits count the configuration a user sees; PenguinSlicer may take an Onshape group past 20 filaments | E:305-311 | Safe as a default |
| Today's one saved configuration is turned into differences at each read until its first save; a built-in default entry it lacks appears | E:323-329 | Safe as a default: one configuration exists, the owner's |
| All 100 history entries keep their differences (about 27 MB at every limit, calculated) | E:217, E:307 | Safe as a default (the owner's file names it as the agent's default) |
| Put back restores the differences over the built-in default as it is now | E:221-223 | Safe as a default |
| A filament with no High Flow form stops being offered on a High Flow nozzle if the one-off slice shows Orca does not use standard values | C:329-331 | Safe as a default; tell the owner if it happens |
| The row text "Standard nozzle values on a High Flow nozzle." and the menu entry "Automatic: ..." | C:149, G:161 | Safe as a default, for the mockup |
| The slice service writes a profile's filament changes under the catalog filament's own name; the sliced file names the catalog filament | G:186-188 | Safe as a default |
| The copy command writes under the built-in default's filament of the same name and catalog filament, else a new filament, and the source Onshape group keeps its own | G:240-245 | Safe as a default |
| The guide page's name "Getting a Bambu Lab printer ready for PenguinSlicer", the links' words, the first-prints line's words | O:114-125, O:149 | Safe as a default, for the mockup |
| The sentences naming LAN Only Mode and Developer Mode stay on the page | O:114, O:166 | Safe as a default: they say what PenguinSlicer needs; but finding 17 |
| The removal question for a printer connector drops "Nobody in ... can send to them until they are added again." | S:242-244 | Safe as a default |
| "The group details" keeps its name | E:71 | Safe as a default once finding 33 is applied in prose |
| The old page leaves out profiles with filament changes | G:278-281 | Not safe as written: finding 26 |
