# Feedback round 4: the owner's read, adversarial review

Written Thu 2026-12-17 00:09 PT. Reviewed: the front door
[before other Onshape groups](../../../plans/2026-12-15-before-other-groups.md) and the five
specs ([several printers](../../../specs/2026-12-15-several-printers-design.md),
[editing](../../../specs/2026-12-15-editing-a-groups-configuration-design.md),
[the wider profile catalog](../../../specs/2026-12-15-wider-profile-catalog-design.md),
[Onshape group profiles](../../../specs/2026-12-15-group-profiles-design.md),
[other Bambu Lab models](../../../specs/2026-12-15-other-bambu-models-design.md)), read whole;
the details files read where a main document relies on them. The Sentry design was not
reviewed. Checked against sections 8 to 11 of [the owner's feedback](../owner-feedback.md) and
against the mockup served at `http://127.0.0.1:6240/index.html`. No document was edited.

Paths below are short: `plan` is `docs/plans/2026-12-15-before-other-groups.md`; `printers`,
`editing`, `catalog`, `profiles` and `models` are the five main specs in `docs/specs/`, and
`<name>-details` the details file beside each. A mockup screen is written as its address,
`#setup=<setup>&s=<screen>`.

20 findings: 6 serious, 6 moderate, 8 low.

## Findings, most serious first

### Serious

1. **The Preview step is said to name no printer, against the owner's confirmation and the
   mockup.**
   - `printers`:54-55 — "The Layout step's line keeps only the sizes, "340 × 320 mm, up to
     340 mm tall, 12 mm apart"; the Preview step names no printer." — The sentence before it
     (`printers`:50) puts the summary with the printer and the nozzle "at the top of every step
     from Settings on", so the paragraph contradicts itself, and the owner confirmed in section
     11 that "the filament, profile, printer and nozzle line is on the Preview and slicing
     screens as well". The mockup shows it there: `#setup=one&s=preview-line` reads "Shop H2S ·
     0.6 mm High Flow nozzle" under "PETG · Structural", and `printers-details`:69 lists the
     Preview step. — Replace the clause with what was meant: the Preview step's slicing card and
     result add no line of their own for the printer, which the summary above them names.

2. **What an Onshape group with no printer chooses from is told two ways, and a printer type
   for download carries a nozzle the menus do not use.**
   - `catalog`:115-118 — "An Onshape group with no printer, or one that downloads for a printer
     it has not added, adds printer types "for download" in the Printers section … An Onshape
     group with no printer and none for download slices for the built-in default's printer
     type" — This reads as: with no printer, add a printer type for download to slice for
     anything but the H2S. `printers`:62-64 says the opposite: "With no printer, **Printer
     type**, the models PenguinSlicer slices for", and the mockup agrees with `printers`:
     `#setup=none&s=settings` lists all nine models under "Printer type" while
     `#setup=none&s=area` shows "For download: None." So the owner cannot tell what "For
     download" is for when there is no printer, nor whether the menu changes once an entry is
     added. — State once, in `printers` (the owner of the Settings step), what the Printer
     type menu lists with no printer, with and without entries under For download, and make
     `catalog`:115-118 a gist that links there.
   - `printers`:119 — "**A printer type for download** reads "Bambu Lab X1 Carbon, 0.4 mm
     standard nozzle", with Download on." — In the mockup the row reads the model alone, in
     both menus (`#setup=several&s=settings-printer-open` and `#setup=several&s=send-menu`:
     "For download / Bambu Lab X1 Carbon / Bambu Lab P1P"; `#setup=several&s=send-download`:
     "Printer: Bambu Lab X1 Carbon", "Nozzle chosen: 0.4 mm standard"), and `printers`:67-68
     offers "the model's sizes and flows" for it, so the entry's nozzle is only where the Nozzle
     menu starts (`printers-details`:42). Two entries of one model with different nozzles would
     be two identical rows. — Say what the entry's nozzle does (the nozzle preselected), what
     the row reads in the two menus, and what two entries of one model show.
   - `printers-details`:259 and `catalog-details`:300 — "None. Add a printer type to slice for
     a printer PenguinSlicer does not send to." — This sentence, on every no-printer and
     one-printer screen of the Printers section, is in the details only; it is the one sentence
     that tells a user what For download is for. — Quote it in `printers`:207-209.

3. **"Printer type" means a model with a nozzle size and a flow in the terms, and a model in
   the text and on the screen; "a model with one nozzle" is also the phrase for a
   single-nozzle model.**
   - `catalog`:24-25 — "A **printer type** is an Orca printer profile with a flow: a Bambu Lab
     model with one nozzle" — That is the definition (57 of them, `catalog`:76). Against it:
     `printers`:63 and `#setup=none&s=settings` use "Printer type" as the label of a menu of
     models, with the nozzle chosen in the next menu; `profiles`:7-8 "serves every printer type
     and nozzle", `profiles`:48-49 "for the printer type and nozzle chosen", `plan`:259-260
     "every printer type and nozzle … for the printer type and nozzle size" all treat the
     nozzle as separate from the printer type; `printers`:148 "another of the same printer type
     … has the nozzle chosen fitted". — Keep "model" for the model everywhere (the menu's label
     included, or say outright that the label on screen is a different use), and write "every
     printer type" without "and nozzle".
   - `plan`:58-59, `catalog`:5, `catalog`:66, `catalog`:328-329 — "the Bambu Lab models with one
     nozzle", "every model with one nozzle" — Here "with one nozzle" means not a two-nozzle
     printer, while `printers`:16, `editing`:38, `profiles`:26, `models`:31 and `plan`:215-216
     define a printer type with the same words, "a Bambu Lab model with one nozzle", meaning a
     model taken with one chosen nozzle. — Define the printer type as "a model with one nozzle
     size and flow" and call the others "single-nozzle models".
   - `editing`:46 and `catalog`:33 — "**Print settings** are Orca's named settings for one
     printer type" — They are for one Orca printer profile (a model and a nozzle size), the
     same for both flows, as `profiles`:31, `profiles`:71-72 and `catalog`:86-87 say. — Say
     "for one model and nozzle size".

4. **"Print settings" names two things: one of Orca's named sets, and the single settings a
   user changes.**
   - `catalog`:33-36 — "**Print settings** are Orca's named settings … A **print setting** is
     one value they hold" — The plural of the second is the first. `plan`:222 "16 print
     settings" and `catalog`:86 "150 print settings under 45 names" count named sets;
     `plan`:264 "advanced settings change print settings only (334 of them)" and `profiles`:16
     "any of 334 print settings" count single settings. On screen the same words head both:
     the Settings step's line "Print settings: Orca's 0.30mm Standard @BBL H2S 0.6 nozzle"
     (`#setup=one&s=settings`) is a named set, and the tab "Print settings · 2 changed"
     (`#setup=one&s=profile-adv`) is single settings. The renaming from "process profile"
     created this. — Give the named set a name that cannot be a plural of the single setting
     (for example "Orca's print preset", or keep "print settings" for the set and write
     "settings for printing" or "334 settings" for the single ones), and use it in both counts.

5. **Whether Download and Put back from a file work inside Onshape's panel is not known, and
   only the details file says so.**
   - `editing`:363-371 (Risks and what is not known) — the list holds no line on it — while
     `editing-details`:652 says: "Chrome lets a page save a file it made and read a file the
     user chose, inside Onshape's panel | … seen in a browser tab only | Believed for the panel
     | Download and Put back from a file would not work inside the panel; they work in a
     browser tab". The panel is where most users are, and the owner asked for both as
     protection against another user's changes. — Add the risk to `editing`'s list in one
     sentence, with what a user in the panel would do if it fails (open PenguinSlicer in a
     browser tab).

6. **An Onshape group whose only printers are not supported is told it has no printer.**
   - `printers`:91-93 — "**With no supported printer** the Send step reads … "This Onshape
     group has no printer yet." / "To add one, press No printer at the top of the panel."" —
     An Onshape group that added only an H2D, a P2S or a printer whose model is not known has
     a printer, listed in its Printers section with its line, and reads that it has none, on
     the Send step, on the Settings step ("For a download. This Onshape group has no printer
     yet.", `printers`:64) and in the icon ("No printer", `printers-details`:54). The value
     does not exist in that case, against the wording rule, and a P2S owner is the likeliest
     early case since `models`:95-99 invites it to be added. — Give this case its own words
     ("PenguinSlicer cannot send to this Onshape group's printer yet."), or say in the spec
     that the no-printer words are accepted for it.

### Moderate

7. **A printer whose fitted nozzle the catalog lacks: supported in the specs, drawn as not
   supported in the mockup.**
   - `catalog`:237-238 — "A fitted nozzle outside the catalog (an A1 reporting High Flow) | Can
     be chosen; that nozzle is not offered | On the printer's screen, under its nozzles" — and
     `models`:33-35 says such a nozzle "is only not offered". At
     `#setup=several&s=printers-unsupported` the rows "Shop A1" and "Old P1P" show only the
     line ("PenguinSlicer cannot slice for a Bambu Lab A1 with a 0.4 mm High Flow nozzle."),
     with no model, state or count of nozzles, exactly as the H2D and P2S rows beside them.
     The mockup is the reference for the look, so a builder has two answers. — Say in
     `printers`:204-207 what such a printer's row reads in the Printers section, and note that
     the mockup's two rows are of the earlier text.

8. **Put back from a file: the question's words differ between spec and mockup, and do not
   fit another Onshape group's file.**
   - `editing`:250-253 — "penguinslicer-6238-2026-12-15.json holds the configuration of 6238
     (Popcorn Penguins) after Alex Chen's change of Tue Dec 15, 4:32 pm: the filaments PA6-CF,
     PETG and TPU, with 9 profiles. Put back this Onshape group's changes as they were in this
     file?" — The mockup at `#setup=one&s=history-file` reads "penguinslicer-6238-2026-12-15.json
     was saved after Sam Rivera's change of Tue Dec 15, 4:32 pm. It holds the filaments PA6-CF,
     PETG and TPU, with 8 profiles." and does not name the Onshape group, which the owner asked
     for in section 11. The spec's words are the right ones; nothing says they replace the
     mockup's. And for the case the owner decided, a file from another Onshape group, "Put back
     this Onshape group's changes as they were in this file?" and the entry "Put back this
     Onshape group's changes from the file …" (`editing`:255-256) are untrue: the changes were
     never this Onshape group's. — Say that the spec's sentence stands over the mockup's, and
     add the example for another Onshape group's file, with what the user is told is replaced.

9. **The design target for the number of filaments is missing.**
   - `editing`:82-86 and `editing`:309 — "each filament of the Onshape group, alphabetically"
     … "At most 20 filaments" — The owner set in section 9 "Design target: fewer than 10
     filaments, most commonly fewer than 5". Each filament is a section of the one list, so the
     target is what the list and the menu below 480 px are designed for; neither the main specs
     nor the details state it, and the only figure given is the limit of 20. — Add one sentence
     to rule 2 of `editing`: designed for fewer than 10 filaments, usually fewer than 5, and
     what the list does up to the limit of 20.

10. **A printer that is not connected still shows a nozzle "on it now".**
    - `printers`:15 — "its **fitted** nozzle the one it reports on it now" — For a printer
      whose printer connector is offline nothing is reported now; `printers-details`:23 makes
      fitted "the last reported". The mockup at `#setup=several&s=printer-offline` marks "0.6 mm
      High Flow / On Alex's X1C now" on a printer that reads "Not connected", and
      `printers`:65-66 preselects and marks the fitted nozzle "on Shop H2S now" at the Settings
      step without saying what a not-connected printer shows. The nozzle may have been swapped
      since. — Say in `printers` what the Settings step and the printer's screen show for a
      not-connected printer (the nozzle last reported, in words that say so, or no mark).

11. **"Go back to Shop H2S" on the Send step is in the mockup and not in the spec.**
    - `printers`:153-161 — the table of four changes names **Change settings**, **Slice for
      Alex's X1C** and **Lay out for Alex's X1C**, and "Go back to Shop H2S" only on the Layout
      step — The mockup shows the button "Go back to Shop H2S" on the Send step itself in every
      case that needs work: `#setup=several&s=send-no-hf`, `send-slice-again`, `send-lay-out`
      and `send-settings`. — Add it to the table: each row that asks for a slice, a layout or a
      setting also offers going back to the printer chosen before.

12. **The printer-status icon with one printer whose nozzle is not known.**
    - `printers`:185-186 — "One glyph, dot and word at the right of the header, unchanged for
      one printer" — At `#setup=one&s=send-one-unknown` the icon reads "Nozzle not known", a
      word the built icon does not have. — Name the word in the sentence, or say the built word
      stays.

### Low

13. **Add a filament asks before leaving in the mockup; the main spec gives the rule to tasks
    only, and calls Add a filament a section.**
    - `editing`:108-110 — "**A task asks before leaving once something was typed in it**" —
      `editing`:58-61 lists Add a filament among the sections, not the tasks; the mockup's
      README and `editing-details`:76-78 apply the question to it ("a box is ticked or a word
      typed"). — Add the clause to `editing`:108-110.

14. **The six approved decisions are written as still open to overruling, and three more of
    the agent's sit beside "no choice is left".**
    - `printers`:351 — "Approved by the owner on Wed 2026-12-16, each overruled here if need
      be" — and `editing`:357-358 — "each can be overruled here" — The owner said they "are the
      owner's decisions now, not open ones". — Drop the clause; the decisions are also already
      stated in the body, so the section can be one line.
    - `profiles`:341-346 — "Decided by the agent from the owner's answers of Wed 2026-12-16,
      each overruled here if need be" — These three (which layer heights Draft and Fine take,
      both flows always shown, Orca's values for the plate's printer type) are not among the six
      approved, yet `profiles`:363 says "no choice is left here". — Either mark them as awaiting
      the owner, each with what it costs, or state them as design without the invitation.

15. **History: small disagreements with the mockup, and what Download saves for an entry that
    is not a save.**
    - `editing`:210 — ""Changed the settings of Structural of PETG."" — The mockup at
      `#setup=several&s=history-putback` reads "Changed the settings of Low fan." without the
      filament. — Note that the spec's form stands.
    - `editing`:223-224 — "**Download** saves that entry's configuration (the differences as
      they were after it)" — Every entry has Download in the mockup (`#setup=one&s=history`),
      printers' and PenguinSlicer's included, though `editing`:54-56 says a change to a printer
      "saves nothing"; that such an entry downloads the newest save at or before it is in
      `editing-details`:466-468 only. — Add that clause.

16. **Terms used before or without their definition (Lens 2).**
    - `plan`:60 — "but for the entries the offered list names" — "offered list" is defined at
      `plan`:71-72. — Move the definition to first use.
    - `plan`:221-223 — "the four H2S Orca printer profiles … 48 Orca printer profiles (12
      models, four nozzles each), which make 78 printer types once each has its flow" — "Orca
      printer profile" is defined only in `catalog`:22-24. — Define it in a clause here.
    - `plan`:58 — "Every printer, process and filament profile" — "process profile" is the name
      the set retired for "print settings". — Use the set's term.
    - `editing`:219 — "after its first entry, outside the 100" — the 100 kept entries are
      introduced at `editing`:228. — Write "not counted among the 100 entries kept".

17. **No document map, and one table's rows written in three specs (Lens 4).**
    - `plan`:573-600 — "The specs" lists what each spec holds but not what to read before it.
      — Add, for each spec, the one spec it rests on (each spec's "What this design needs from
      the others" already knows it).
    - `printers`:113-117, `models`:139-145 and `catalog`:233-238 — the rows of a printer's
      states for its model, with the same sentences quoted in two or three places — `printers`
      is named the table's owner and the other two own the words, so each sentence lives twice.
      — Keep each sentence in the spec that owns its words and let `printers`' table name the
      row and link.

18. **A size said to be not measured in the front door and given in the catalog spec
    (Lens 1).**
    - `plan`:232-233 — "its size for the whole catalog is not measured" — `catalog`:263 gives
      "about 175 kB", calculated. — Say "calculated at about 175 kB, not yet built".

19. **A bullet of "Differences from the code as built" reads as the new behaviour.**
    - `editing`:379-380 — "The header's faint reload glyph becomes the gear; it reads "Config:
      PenguinSlicer default" for an Onshape group that never saved." — `editing`:65-66 says the
      header reads the Onshape group's name "whether or not the Onshape group ever saved", so
      "it reads" is today's, in a sentence that begins with the change. — Write "today it
      reads".

20. **The plate-clear line's new words place the printer at the printer connector (a
    judgement, for the owner).**
    - `printers`:180-181 — ""Check that the plate of Alex's X1C at "Alex's house" is clear and
      PETG is loaded."" — The wording rule forbids placing the printer connector's computer by
      distance from the printer; this sentence places the printer "at" the printer connector,
      which says the same thing from the other side when the connector's name is a place. The
      mockup has these words (`#setup=several&s=send-free`), so the owner has seen them. — If
      the rule is meant to cover it, write "Alex's X1C (printer connector "Alex's house")".

## Disposition by lens

- **Lens 1, the set agrees with itself:** findings 1, 2, 3, 4, 18 and 19. Figures checked and
  agreeing: 12 models, 9 in the catalog; 48 Orca printer profiles, 78 and 57 printer types;
  198 and 150 print settings; 1,997 and 1,467 filament profiles; 233 catalog filaments; 137
  filament profiles and 16 print settings today; 5 of the H2S's 16 slowed; 334 settings; 126
  filament settings as 16, 19, 3 and 88; the limits of 20, 20, 10, 256 kB and 100; seven fault
  tables; nine cases of a printer that cannot be connected to.
- **Lens 2, nothing assumed beyond the prerequisites:** finding 16. The five specs each
  define their terms at the head or link the owning spec's term in one sentence.
- **Lens 3, the facts that matter, in prose:** finding 5 (a risk in the details only) and the
  third bullet of finding 2. No passage of the main documents piles up code-level names; route
  paths, field names and test names are in the details files.
- **Lens 4, each thing explained once:** finding 17.

## Disposition by job

- **Job 1, the owner's decisions of sections 8 to 11:** each item was traced. Contradicted:
  the summary on the Preview step (finding 1). Missing: the design target for filaments
  (finding 9). Weakened: the six approved decisions (finding 14); the question naming the
  Onshape group holds in the spec and not in the mockup (finding 8). Stated and agreeing:
  no Printers link in the steps; one band with Close, navigation only at the top; the list at
  the left from 480 px and a menu below; the named back button; the line under each title;
  one form with Save and Revert on every item, the printer's included; filaments as sections;
  nozzles with no names, a list for each printer starting with the one reported; Settings in
  the order filament, printer, nozzle, profile; the Send step's wait for the swap with the
  second choice; a profile tied to no nozzle; Orca's named print settings picked nowhere; the
  three values on one screen, fetched as it opens, never kept; moving a printer connector by
  its file; Download and Put back from a file, printers never in the file; Uploaded files
  left as built; no colour and no place for a filament; the backlog entry on one nozzle of a
  two-nozzle printer, on the right nozzle.
- **Job 2, the mockup:** 92 screen addresses read as text in the browser, across the three
  setups (a screen that exists in one setup only opens in that one, so a few below were shown
  in another setup than the one listed). No printer: `settings`, `settings-none`, `layout-default`, `preview-line`,
  `send-none`, `area`, `printers-empty`, `filament`, `history-empty`, `pair`, `pair-done`,
  `leave-task`, `icon-none`. One printer: `settings`, `settings-nozzle-open`, `settings-only`,
  `layout-line`, `preview-line`, `send-one-free`, `send-one-mismatch`, `send-one-unknown`,
  `send-one-instead`, `area`, `area-menu`, `printer`, `printer-shown`, `nozzle-add`,
  `nozzle-add-taken`, `nozzle-remove`, `change-code`, `change-code-saved`, `change-ip`,
  `connector`, `add`, `download-add`, `filament`, `filament-remove`, `profile-same-name`,
  `profile-adv`, `profile-adv-changed`, `profile-adv-back`, `profile-adv-menu`, `add-profile`,
  `history`, `history-download`, `history-file`, `history-file-done`, `history-file-refused`,
  `leave-back`, `leave-section`, `leave-close`, `search`, `conflict-other`,
  `conflict-removed`, `add-believed`, `remove-printer`, `icon-one-free`, `adv`, `adv-save`.
  Several printers: `settings`, `settings-printer-open`, `settings-nozzle-unknown`,
  `settings-flow`, `settings-notfit`, `layout-removed`, `send-menu`, `send-free`,
  `send-notconn`, `send-printing`, `send-download`, `send-flow-not-reported`, `send-no-hf`,
  `send-same`, `send-slice-again`, `send-lay-out`, `send-settings`, `send-filament`,
  `send-config-changed`, `send-target-removed`, `send-card`, `send-refusal`, `printers`,
  `printer-offline`, `printer-fitted-unknown`, `printer-unsupported`, `printers-unsupported`,
  `profile`, `profile-adv-flow`, `history-putback`, `remove-conn`, `dup`, `details-row`.
  Disagreements: findings 1, 2, 7, 8, 10, 11, 12, 13 and 15. Everything else compared (the
  order of controls and the quoted words on the screens above) agrees with the specs; figures
  that differ only as samples ("6 of 16", "115 °C", dates and names) were not counted.
- **Job 3, the wording rules on every quoted sentence:** findings 6 and 8 (a value that does
  not exist in that case), 10 ("now" for a printer not connected) and 20 (a judgement). No
  quoted sentence says "student", "mentor" or "team" outside the Onshape group's own name;
  none says bare "group"; "PenguinSlicer developers" is used throughout; no new sentence
  calls the user's work a plate ("Your sliced plate is kept until 4:15 pm." is a built
  sentence, in `wizard/src/outage-sentences.js`, and the plate-clear line names the printer's
  own plate); the printer connector's computer is placed only "on the same network as the
  printer"; how the two modes behave is left to the guide page.
- **Job 4, situations left unsaid and risks:** findings 2 (no printer), 6 (only printers not
  supported), 10 (not connected), 5 (a risk in the details only) and 9. Covered and stated:
  one printer (a plain line on both steps, the plate-clear line without the printer
  connector); a printer connector offline at the Send step and on a printer's screen; another
  user saving first, on configuration forms and on a printer's form; a nozzle not reported, on
  the Settings step, the Send step and the printer's screen; a quality that changes nothing on
  a nozzle size, said on the Settings step and in the profiles spec's table and risks.
- **Job 5, one name per thing:** findings 3 and 4. "Printer profile" and "process profile"
  are gone from the five specs but for `plan`:58 (finding 16); "Orca printer profile", "catalog
  filament", "filament", "profile", "quality", "changes", "offered list", "supported",
  "standing", "plate's target", "nozzle chosen", "fitted", "list of nozzles", "band",
  "section", "item" and "task" each keep one meaning across the set, with the one slip that
  Add a filament is a section in the specs and a task in the mockup's README (finding 13).

## Left behind

One snapshot file written by the browser tool at its first command,
`.playwright-cli/page-2026-12-17T08-03-17-745Z.yml` in the worktree, was not removed (this
review ran under a rule of no `rm`). The browser session was closed.
