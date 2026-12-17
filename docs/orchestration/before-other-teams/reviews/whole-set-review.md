# Review of the six specs as one set

Written Wed 2026-12-16, Pacific time, by a reviewer who wrote none of them. It reads the
six specs and their details files against each other, against
[the owner's feedback](../owner-feedback.md), [the writers' brief](../spec-writers-brief.md)
and [the top document](../../../plans/2026-12-15-before-other-groups.md). Nothing was run
and no spec was edited. One fact was checked in the code: the wizard's sentences for a
filament and a profile gone from the configuration (`wizard/src/sentences.js`, lines 62 to
64), which the editing spec and the group profiles spec both quote correctly.

The files, and the letter each is cited by (a details file is the letter with "d"):

| Letter | Spec | Details |
|---|---|---|
| S | [several printers](../../../specs/2026-12-15-several-printers-design.md) | [Sd](../../../specs/2026-12-15-several-printers-design-details.md) |
| E | [editing a group's configuration](../../../specs/2026-12-15-editing-a-groups-configuration-design.md) | [Ed](../../../specs/2026-12-15-editing-a-groups-configuration-design-details.md) |
| C | [wider profile catalog](../../../specs/2026-12-15-wider-profile-catalog-design.md) | [Cd](../../../specs/2026-12-15-wider-profile-catalog-design-details.md) |
| G | [group profiles](../../../specs/2026-12-15-group-profiles-design.md) | [Gd](../../../specs/2026-12-15-group-profiles-design-details.md) |
| O | [other Bambu Lab models](../../../specs/2026-12-15-other-bambu-models-design.md) | [Od](../../../specs/2026-12-15-other-bambu-models-design-details.md) |
| Y | [Sentry](../../../specs/2026-12-15-sentry-design.md) | [Yd](../../../specs/2026-12-15-sentry-design-details.md) |
| T | [the top document](../../../plans/2026-12-15-before-other-groups.md) | |
| F | [the owner's feedback](../owner-feedback.md) | |

A citation "E:112" is line 112 of the editing spec. Severity: **must fix** before the owner
reads the set; **should fix**; **note**.

## Short answer

Each spec reads well alone. As a set they describe three different products at the point
where they meet: how a group's configuration says what a profile slices with on each
printer. E stores a "recipe" for each printer profile; C works the filament profile out
from a catalog filament and the printer; G writes today's one-printer shape and ties a
group's filament profile to one printer's filament profile. Because of that, all three
stories below stop before a print: a new group with a P1S cannot slice with any profile of
the built-in default and has no screen to fix it; a user who changes to a printer of
another model at the Send step meets "is not set up for" with no way to set it up; and a
group's filament profile saved on one printer has no form on another model.

Twelve findings must be fixed before the owner reads the set (M1 to M12), 33 should be fixed (H1 to H33) and 8 are notes (N1 to N8). The
owner has seven choices in the specs; seven decisions writers took should join them (P1 to
P7).

## Must fix

### M1. The configuration document is designed three ways

- **Where.** Ed:41-128 (format 2: `catalog`, `group_profiles`, `filaments[].profiles[].recipes[]`,
  ids); Gd:93-111 and Gd:217-239 (a top-level `filament_profiles`, and a profile written as
  `{name, purpose, printer, filament, process, overrides}`); C:172-176 and Cd:192-195 (a
  filament made by a tick, with one profile "Standard" that "names, for each printer
  profile, that profile's machine `default_print_profile`").
- **What is wrong.** G's save writes format 1's profile shape, which Ed:143 refuses ("format
  1 is refused with rule 2: no page writes it"). G puts a group's filament profiles in
  `filament_profiles` (0 to 40); E puts them in `group_profiles.filaments` (proposed 0 to
  50, Ed:88). E has a list `group_profiles.processes` that no spec fills. E identifies a
  filament and a profile by a hidden id so that "a rename only changes the name shown"
  (E:193-194); G keeps "today's identity: its name" (G:235) and says "Renaming a profile
  does the same to a plate that had it chosen" (G:148-149), that is, the plate switches
  profile.
- **Fix.** E owns the document and writes its one shape after M2, M3 and M4 are settled.
  G changes: it writes into E's shape (a recipe per printer profile, E's list for group's
  filament profiles, E's ids), drops its own `filament_profiles` rows and its rename rule,
  and takes E's limit or E takes G's 40. E drops `group_profiles.processes` or says what it
  holds.

### M2. A printer profile is one name in E and two fields in C

- **Where.** C:17-19 ("A **printer profile** is an Orca printer profile together with a
  nozzle flow"), C:255-257 ("They travel as two fields, never joined into one string");
  E:38-39 ("A **printer profile** is Orca's profile for one printer model with one nozzle
  (\"Bambu Lab H2S 0.6 nozzle\")"); Ed:52, Ed:69, Ed:86 (`catalog.printers` and a recipe's
  `printer` are single strings).
- **What is wrong.** E's document cannot tell the H2S 0.6 mm standard nozzle from the H2S
  0.6 mm High Flow nozzle, which is the case the whole catalog work exists for (C:35-39).
  The same words name two things.
- **Fix.** E takes C's definition and stores `{printer, nozzle_flow}` wherever it stores a
  printer profile; E's terms section uses C's two terms ("Orca printer profile", "printer
  profile").

### M3. A group's filament names a catalog filament in C and one printer's filament profile in E and G

- **Where.** C:20-23 and C:277-278 ("a filament that names a catalog filament, not one
  printer's filament profile"); Cd:21 ("a configuration's filament entry ... names one
  alias"); Ed:53 (`catalog.filaments` holds "Generic PETG @BBL H2S"), Ed:70 (a recipe's
  `filament`), E:112-113 (Add a filament asks for "the filament profile it uses on each
  printer profile"); G:31-33 and G:166 ("The parent is a catalog filament profile fitting
  the group's printer"), Gd:224.
- **What is wrong.** C shows that "Bambu PETG HF on this printer profile" always means
  exactly one filament profile (C:79-82), so a filament needs only the catalog filament's
  name. E asks the user to pick a filament profile for each printer profile, and G's parent
  is one printer's filament profile ("Generic PETG @BBL H2S"), so a group's filament profile
  has no form on any other model. That breaks story 3.
- **Fix.** E's filament names a catalog filament (C's alias). G's parent becomes a catalog
  filament, and the slice service takes the filament profile of that catalog filament that
  fits the plate's printer profile; G's check at a save runs for each printer profile the
  group slices for, not for one `printer` (Gd:173). E's Add a filament stops asking for a
  filament profile for each printer profile.

### M4. Nobody gives a profile its form for a printer profile, and no screen can

- **Where.** E:173-177 ("an added printer profile gives each configuration profile a recipe
  from the matching catalog profiles, which the [wider profile catalog] works out") and
  E:285-286 (the need); C:172-174 (only a newly ticked filament's "Standard" gets Orca's
  default process profile); C:284-286 (C asks G for "a configuration profile naming a
  process profile for each printer profile it is used on"); S:82 and S:339-341 (S asks G and
  C for the form "or the word that the profile has no form for that printer"); E:106-107
  ("What a profile slices with is edited on the profile's own screen, which the [group
  profiles design] owns"); G:139-140 ("Settings are changed where they were made: pick the
  profile, change it in advanced settings, Save as profile, Replace").
- **What is wrong.** E needs a matching rule from C; C gives none for profiles that already
  exist. C needs the per-printer process from G; G's profile has one. E says G owns the
  profile's own screen; G has no such screen, and its way to change a profile starts with
  picking the profile on a plate, which a profile with no form for the plate's printer
  cannot be. So a profile that reads "Structural is not set up for Alex's X1C." (S:82) or
  "Draft has no process profile for Bambu Lab X1 Carbon 0.4 nozzle, so it is not offered
  for it." (E:176-177) can never be set up. The process profiles of the built-in default
  are H2S 0.6 mm names (Ed:54), so this is every profile of every new group with another
  printer.
- **Fix.** One spec owns "a profile's form for each printer profile": E for the shape, C for
  the rule that fills it when a printer profile arrives (same process name before " @"
  where one fits, else Orca's default process profile for that printer profile, the
  replaced settings kept; the rule and what a user is told when it falls back are C's to
  write), and G for the screen where a user changes one form. G adds that screen or E takes
  it back. S, E and C then use one sentence for a profile with no form.

### M5. Three rules for the printer profile a plate starts on, and no way to choose one before the Send step

- **Where.** S:55-59 ("the printer this user last sent to in this group, and otherwise the
  group's first printer by name. A group with no printer slices for the printer profile its
  configuration names"); E:217-218 and Ed:86, Ed:208-209 ("the first is the one a new plate
  starts with"; "until the several printers design says otherwise"); C:110-112 ("A group
  with no printer enables one or more printer profiles \"for download\" and slices for one
  of them"); C:282-283 (C needs from S "the printer choice offering the printer profiles
  enabled for download beside the group's printers"); C:144-145 ("Choosing a printer it fits
  makes it available again"); S:63-67 (the menu exists only at the Send step, with two or
  more printers).
- **What is wrong.** S's menu lists printers only, so C's need is unmet: a group with no
  printer and two printer profiles for download cannot say which, and a group with one
  printer cannot download for another. C's sentence at the Settings step assumes a choice of
  printer that exists only after a slice. E's order of `catalog.printers` and S's rule both
  claim to pick the starting printer profile. E's own story (E:170-173: add "Bambu Lab X1
  Carbon 0.4 nozzle", Save, Back to the plate) leaves the plate on the H2S, which is still
  first.
- **Fix.** S owns one rule, stated once, for groups with printers and without, and E and C
  link to it. S's printer choice lists the printer profiles for download beside the
  printers (C's need), and S says where a user changes it when no slice exists yet. Whether
  that is only the Send step is a choice for the owner (see the owner's choices, P1).

### M6. The configuration area's sections are named and owned twice

- **Where.** E:79-86 (sections Printers, Filaments, Slicer profiles, Profiles made here,
  Uploaded files, History); C:153-155 ("gains a screen \"Profiles\" with three tabs:
  \"Filaments\", \"Printers\" and \"Print settings\""); G:48 and G:133 ("a **Profiles**
  screen"); S:132 ("The printers' screen"); E:100-115 (the Filaments screen: add, rename,
  colour, place, remove a filament and its profiles); C:172-178 (a tick adds a filament to
  the Filament menu, an untick removes it and its profiles); G:135-140 (rename and remove a
  profile "under its filament").
- **What is wrong.** Two screens are called "Profiles" by their writers and "Slicer
  profiles" and "Profiles made here" by E. "Printers" is E's section for S's screen and also
  a tab of C's. "Filaments" is E's section and also a tab of C's. A filament is added in two
  places with two results (E's form, C's tick), and a profile is renamed and removed in two
  places (E's filament screen, G's Profiles screen). C asks G for "a group's filament
  profile listed in the Filaments tab beside the catalog's" (C:286); G does not list one
  there, and says of it "nothing else can pick it" (G:150-151).
- **Fix.** E owns the list of sections and their names and the other three use them. A
  proposal: **Printers** (S's screen, with C's line of which printer profile each printer
  selects and C's "for download" list under it, so C needs no Printers tab); **Filaments**
  (one screen: the group's filaments, with C's search of catalog filaments as its "Add a
  filament", so a filament is added one way); **Profiles** (G's screen, where a profile is
  renamed, removed and given its forms; E's filament screen then links to it and keeps no
  Remove of its own); **Print settings** (C's list, for reading); Uploaded files; History.
  C says whether a group's filament profile can be the base of a new filament, or drops the
  need.

### M7. Two specs save the same document with opposite rules when another user saved first

- **Where.** E:133-146 ("the screen keeps the user's entries and shows an amber message";
  "Nothing is merged unless the user presses it"; the message names the user and the time);
  G:120-131 ("the page reads it again and makes the same save on the newer document,
  without a word"; "Another user saved a profile named Low fan for PETG while you were
  saving"); E:289-290 (E expects "saving from advanced settings through this design's save
  and history"); Ed:112-114 ("The front server still checks no name against the profile
  catalog and no override against the table of settings"); Gd:246-251 (`PUT` asks the slice
  service to check, and "the slice service unreachable answers `503` ... and writes
  nothing").
- **What is wrong.** A user is told different things for the same event depending on which
  screen saved. E's contract text says the front server checks nothing against the catalog;
  G makes every save of a profile wait on the slice service.
- **Fix.** E owns saving: one rule for a save that meets a newer document and one form of
  message, which G uses with its own item names. E's details take in G's check before the
  write, and E's "When things fail" says a save is refused while the slice service cannot
  be reached.

### M8. A printer whose model or nozzle is not known, or cannot be sliced for, is shown three ways

- **Where.** S:84-85 ("greyed with \"Waiting to hear the nozzle of Alex's X1C.\""), S:82
  ("greyed ... It cannot be chosen"); O:109-120 ("Its row in the Send step's printer menu
  reads \"Shop H2D · Download only\", and it can be chosen"; for a model not known, "The
  printer has not told PenguinSlicer which Bambu Lab model it is ... You can download the
  sliced file"; for a model outside the catalog, "PenguinSlicer cannot slice for this model
  or send to it yet."); C:102-107 ("PenguinSlicer cannot slice for a Bambu Lab H2C."; "
  PenguinSlicer reads this printer's nozzle when the printer connector reaches it.").
- **What is wrong.** For a model not known, S greys the entry and O lets it be chosen for
  download. For a model outside the catalog, O and C each have a sentence. O's row lives in
  a menu that S shows only with two or more printers (S:63-64), so a group whose one printer
  is an H2D sees no row. O's line for a model outside the catalog offers a download of a
  plate that cannot have been sliced for it.
- **Fix.** S owns one table of the states of a printer in the choice (free, printing, not
  connected, nozzle not known, model not known, model outside the catalog, cannot be sent
  to, profile has no form), with for each: whether it can be chosen, what the row reads and
  the line shown, in a group with one printer and with several. O and C supply the words for
  their rows and delete their own placements.

### M9. An entry the offered list has dropped still slices in C and is refused in G

- **Where.** C:127-129 ("A group that already uses it keeps it: it still slices, marked \"No
  longer offered\""), C:212-213 ("The slice service does not read the offered list");
  G:199-203 ("**A parent the catalog no longer holds** (an Orca upgrade, or the offered list
  dropping it): slicing with the profile is refused with \"... which PenguinSlicer no longer
  offers.\""); C:179-181 (left the list: "No longer offered", usable; lost: "PenguinSlicer
  no longer offers this filament.").
- **What is wrong.** G refuses what C keeps working, and the slice service G relies on does
  not read the list. C itself uses nearly the same words for the state that still works and
  the state that does not.
- **Fix.** G follows C: only a parent the profile catalog no longer holds is refused. C
  rewords the lost state so that it cannot be mistaken for "No longer offered" (for
  example "PenguinSlicer can no longer slice with this filament."), and G's sentence and
  code name (`slice.filament_parent_not_offered`, Gd:211) follow.

### M10. Three specs change the printer connector, and each takes the one upgrade as its own

- **Where.** F:17-18 ("One printer connector exists; the owner upgrades it when the change
  ships"); S:264-274 and S:302 ("Start the shop's printer connector again once after the
  deploy"); O:257-258 ("upgraded once, with the rest of this work"); Y:256-259 ("changes
  with this work and is upgraded with it"); T:492-493 ("each written, reviewed and approved
  alone").
- **What is wrong.** Only S says what the relay does with a connector of before (the ability
  `several_printers`, Sd:164-167). O changes the merge, the start command and the sync
  answer with no ability; Y adds `frames`. Built as three releases they are three restarts,
  or connectors running a mix nobody designed.
- **Fix.** T says the three connector changes ship as one connector release with one
  restart, and S's upgrade section owns it; or O and Y each name the ability the relay reads
  and what a connector without it gets. O's and Y's "Older pages and the printer connector"
  sections link to S's.

### M11. The story of a new group with another printer does not work, and E states it as four presses

- **Where.** E:170-178; C:98-100 ("No screen asks for a printer's nozzle; the page follows
  the printer"); C:183-189 (the only printer profile a user adds by hand is "for download");
  Sd:88-91 (the printers' screen "is not part of the configuration document and does not go
  through the configuration's save").
- **What is wrong.** E has the user add a printer profile by hand in "Slicer profiles"; C
  has no such control for a group with a printer, and S's adding a printer writes nothing to
  the configuration. So no spec says how the printer profile a real printer selects gets
  into `catalog.printers`, which E's rules 9 and 11 (Ed:103-109) require before any profile
  can have a recipe for it. The group stays on "Config: PenguinSlicer default" with the H2S
  first.
- **Fix.** Decide, in E with C and S: either the configuration lists only printer profiles
  for download and the printer profiles of real printers are taken from the printers (then
  E's rules 9 and 11 change, and forms are worked out by M4's rule when missing), or adding
  a printer saves its printer profile into the configuration (then S's add goes through E's
  save and history). E rewrites its story to the one that holds.

### M12. Typed names would reach Sentry

- **Where.** Y:226-228 ("built from a fixed list of named fields ... and free text never
  travels"); Yd:186 (a slice job's start line carries `printer`, `filament`, `process`);
  G:216-217 ("Profile and setting names may go to Sentry: they are neither part names nor
  serial numbers"); Gd:189 (`filament_profile_name` is the name the slice job and the log
  carry); O:252-253 ("They never go to Sentry, whose note names the model and the printer's
  name only"); S:344-345 and Od:166-168 (the line carries the printer's id).
- **What is wrong.** A group's filament profile name and a printer's name are typed by a
  user ("Alex's X1C", up to 90 characters for a profile). A user can type a part's name or a
  person's name there. Y's planted-values test would not catch it, since the value is not a
  part name by its field.
- **Fix.** Y states that a name a user typed never travels: a slice job's line carries the
  parent catalog filament's name and a yes or no for "a group's filament profile"; a printer
  and a printer connector are named by id only. G:216-217 and O:253 change to match.

## Should fix

### Seams

- **H1. The model's words.** C:287-288 needs "the printer's model in the catalog's words
  (\"Bambu Lab H2S\")"; Sd:187 keeps `model` "as the printer connector reports it"; Cd:306-308
  notes "the relay's model names today are \"H2S\""; O:73-74 says "\"Bambu Lab P1S\" is the
  model the printer reports" while O:265 keys by "P1S"; Od:92 compares "after removing a
  leading \"Bambu Lab \"". No spec fixes the form in the printer object. Fix: S fixes one
  form of `model` in the printer object and the printer record; O and C use it.
- **H2. O is written for one printer in a sync.** Od:122-125 ("The sync answer gains
  `printer_family` for the printer the sync names") and Od:76 (`model_standing` is `null`
  "with `no_printer`") against Sd:256-272 (a sync carries a list of printers; the answer
  lists `printers`). Fix: O puts `printer_family` on each entry of S's `printers` answer and
  drops the single-printer wording.
- **H3. Two-nozzle models.** O:61 and O:115 ("PenguinSlicer can slice for a Bambu Lab H2D")
  against C:119-123 and C:292-295 ("until then those printer profiles are not offered").
  O:35 says "Every model in the profile catalog is offered for slicing." Fix: O's standing
  "slicing only" and its sentence depend on C's offered list holding a printer profile of
  the model; where none is offered the row reads as a model that cannot be sliced for.
- **H4. O designs a field of the sliced file that it asks C for.** O:374-376 asks C that
  "every printer profile names the model it is for, in a form the sliced file's summary can
  carry"; Od:110-118 then adds `printer_model` to the summary itself; C's and Cd's
  differences do not list it, and Sd:42-44 decides "takes the plate as it is" from other
  fields. Fix: C lists the summary's `printer_model` as its change; S's rule reads it.
- **H5. The table of settings.** Gd:153-161 adds `filament_settings` with "no new `format`"
  and says "`catalog.filaments` is unchanged"; Gd:278-280 marks a profile "from the table
  alone"; Cd:232-248 makes format 2, in which the table loses `process_values` and every
  `catalog` list but `printers`. Fix: G writes its fields into C's format 2 and reads lost
  parents from C's entries answer.
- **H6. G's single-printer wording.** Gd:70-72 ("the nozzle kind of the configuration's
  printer"), G:166, Gd:173 (one `printer` in the check). Fix: "the plate's printer profile"
  throughout, with M3.
- **H7. C's need of E to read the catalog entries again.** C:278-279 ("the page reading its
  catalog entries again when the configuration changes"); E:182-183 reads the configuration
  only. Fix: E says the read of a changed configuration is followed by C's entries read.
- **H8. A slice again for another printer and a newer configuration.** S:80 ("slices the same
  parts, layout and profile for that printer") against E:185-189 (a newer configuration is
  taken when the user goes back to an earlier step, and Preview before submitting takes it
  at once). The profile may have changed or gone between the two slices. Fix: S says which
  configuration the second slice uses and what the user is told when the profile is gone.
- **H9. What Sentry needs from E, and what E asks of Sentry.** Y:322-323 needs "every
  failure it adds has a code with its kind"; Ed:217-222 gives codes with no kind. E:291-292
  asks "whether an unusable saved configuration is a Sentry error or a log line only";
  Y:78 and Yd:83 send nothing for configuration lines and do not answer. Ed:177-178 adds
  `configuration_history_failed`, which Yd:78 does not list. Fix: E adds the kind column; Y
  answers E's question and lists the line.
- **H10. Lines the other specs add are in no row of Sentry's table.** `printer_chosen`
  (Sd:66-70), `printer_record_upgraded` (Sd:230), `catalog_lost_shown` and
  `printer_profile_none` (Cd:182-186), `printer_model_not_yet_seen` (Od:166). Yd:64-94 names
  events one by one with no rule for an event it does not name. Fix: Y states the rule for
  an event not in the table (nothing is sent) and adds these.
- **H11. A model not yet seen: who hears.** O:204 and O:217-219 ("Sentry note to the owner";
  "once a printer for each start of the front server") against Y:20-21 ("A **note** ...
  never mailed"), Y:174-175 ("sent once while it stands and remembered seven quiet days")
  and Y:315 ("Notes send no mail"). The owner hears only at the next regular look. Fix: O
  says so, or Y sends this one as an error mailed once for each model (the owner's choice
  P6).
- **H12. Unknown fields of a believed model become Sentry errors.** O:144-145 ("one line goes
  to the log, as today") and Od:104; Yd:87 sends the relay's `printer_report_unread` as an
  error, grouped by `[part, kind, subject]` (Yd:145), with no model. The first P1S mails as
  a fault, and for seven days hides the same line from an H2S. Fix: Y groups this line by
  model and field, and sends it as a note while the model's standing is believed.
- **H13. The day's ceiling of printer messages.** Y:177-178 and Yd:239 (a printer connector
  "past 80% of the relay's 1 GB day"); S:293-294 ("several printers multiply it"); O:212-213
  relies on a new model's messages reaching the log bucket whole. A printer connector with
  three printers reaches the ceiling and a new model's messages are cut. Fix: S says whether
  the ceiling is for each printer.
- **H14. "Error tracking" for each printer.** F:19-20 asks for each printer "its own
  delivery job, print stop, last ending, error tracking". S:44 gives "troubleshooting";
  Y's limits are by printer connector (Y:126) and its field lists (Yd:305-312) do not say
  that `printer_event` and `connector` lines carry the printer's id. Fix: Y adds the
  printer's id to those rows; S says "error tracking" in the owner's words and what it
  covers.

### Contradictions with the owner's direction or the top document

- **H15. A second way into configuration.** F:25-26 and T:70 ("All configuration is reached
  from one button or menu item"); C:198-199 holds to it ("The Filament menu holds no link to
  this screen"); S:129-130 adds "a quiet link, **Printers**" in the printer details, and
  S:176-178 links troubleshooting steps to the fields. Fix: S drops the link or the owner
  allows it (choice P4); the set uses one rule.
- **H16. Printers are outside the record of who changed what.** T:136-137 ("with a record of
  who changed what"); E:86 offers History as a section of the whole area; Sd:88-91 keeps the
  printers' screen out of the configuration's save, so adding, renaming and removing a
  printer or a printer connector leave no entry. Fix: E's History says it covers the
  configuration document only, or S's writes add entries (choice P5).
- **H17. One Sentry project or two.** T:295-296 ("One Sentry project for the server side ...
  and one for the pages") against Y:12-14 and Y:41-43 (one project; the page never talks to
  Sentry). Fix: Y names this in its differences from the earlier plan, and T is corrected
  when the feedback is applied.
- **H18. Three rules for a page loaded before the deploy.** E:261-262 and Ed:124-128 (format
  1 served with no end); C:245-247 ("the release after removes it"); Sd:246-247 ("retired in
  the first release after the log shows no request to it for 7 days"). E's format 1 view may
  name a printer profile (Ed:125) that C's format 1 table, "today's H2S High Flow entries"
  (C:247), does not hold, and a page of before sends no nozzle flow, which means High Flow
  (C:248). Fix: one rule for retiring a shape kept for pages of before, stated in E and
  linked; E's format 1 view serves the built-in default's H2S entries when the first
  printer profile is not one a page of before can slice for.

### Limits and figures that differ

- **H19.** Group's filament profiles: 40 (G:258) against "*proposed* 0 to 50" (Ed:88).
  Printer profiles: 10 in a configuration (E:243) against "at most 20 printer profiles" in a
  request (Cd:254). `catalog.processes` and rule 10 (Ed:87, Ed:105-107) have no use under
  C's recommended option A (C:321-323). Fix: E's table holds each limit once and C and G
  cite it.
- **H20. A tick is a save.** E:123-126 ("Every section screen has its own **Save**, which
  saves that one change") and E:248 (20 saves a minute, 100 kept) against C:172 ("Ticking a
  row adds a filament"): a group setting up a dozen filaments spends a dozen history entries
  and nears the limit, and C does not say whether a tick saves. Fix: C's screen collects
  ticks and saves them once, as one history entry.

### One name per thing

- **H21. The entry of the Profile menu.** "configuration profile" (E:41, C:26), "group's
  process profile" (G:34-39: "what the Profile menu offers ... it is the same thing"),
  "profile" (S:82). The brief's shared word "group's process profile" then names two
  things: G's Profile-menu entry, and E's `group_profiles.processes` with the history word
  `group_process_profile` beside `profile` (Ed:183-184). Fix: "configuration profile" for
  the menu entry in all six; G's term goes.
- **H22. What a profile slices with on one printer profile.** "recipe" (E:42-44), "form"
  (S:82, S:341), "a process profile for each printer profile" (C:284-285). On screen: "is
  not set up for" (S:82), "is not offered for it" (E:177), "Not for this printer" (C:142-143).
  Fix: one term and one sentence, owned by E.
- **H23. Nozzle kind and nozzle flow.** "nozzle flow" (C:18, C:256), "nozzle kind" (C:35,
  C:208, G:275-300), "high-flow" (S:140) against "High Flow" everywhere else. A printer
  profile on screen: "Bambu Lab H2S 0.6 nozzle" (E:171, E:198), "Bambu Lab H2S, 0.6 mm High
  Flow nozzle" (C:19, C:184), "a Bambu Lab X1 Carbon with a 0.4 mm nozzle" (S:80); E:286-287
  asked C for this name and does not use it. Fix: "nozzle flow" with the values "standard"
  and "High Flow"; C's on-screen form everywhere.
- **H24. Process profiles on screen.** C:24-25 ("The screens call them \"print settings\"");
  E:176 shows "Draft has no process profile for ..."; G:43 names the tab "Process". Fix: the
  sentence in E uses "print settings"; G and C agree the tab's name.
- **H25. `catalog.printers` means two lists.** In the configuration, the printer profiles a
  group uses (Ed:86); in the table of settings, every printer profile of the profile
  catalog (Cd:243). Gd:71 cites it without saying which. Fix: E renames the configuration's
  object (for example `enabled`).
- **H26. "Offered".** The offered list (C:28); a profile "not offered" on a printer profile
  (E:177, Sd:68); O's standing "not offered" for a model outside the catalog (O:20, O:116);
  "No longer offered" (C:128) and "is no longer offered for PETG" (G:146-147). Fix: "offered"
  only for the offered list; O's standing becomes "not in the catalog".
- **H27. "Note".** Y's early warning (Y:20-21); O's paragraph on the page ("with a note",
  O:44; "the notes go", O:229); the printer connector's `note` reports (O:213); the
  configuration's `note` field (Ed:92). O:204 writes "Sentry note to the owner", which Y's
  definition rules out. Fix: Y keeps "note"; O calls its paragraph something else ("the
  first-prints paragraph").
- **H28. A model not yet seen.** "a model not yet seen" (O:44), "a model never seen"
  (Y:327, T:249, the brief's table), `model-never-seen` (Yd:240),
  `printer_model_not_yet_seen` (Od:166), "believed model" (O:201). Fix: "a believed model",
  O's defined term, in O, Y and T.
- **H29. "Download only" and "for download".** O:110 (a real printer that cannot be sent to)
  and C:110, C:185 (a printer profile with no printer). Also "Add a printer for download"
  (C:186) adds a printer profile, not a printer. Fix: C's control reads "Add a printer
  profile for download" or the two states get words that cannot be confused.
- **H30. The buttons that decline.** "Keep" (S:182, E:109), "Keep it" (G:145), "Cancel"
  (C:178, G:110), "Keep editing" (E:97); removing a filament asks "Remove Red PLA and its 2
  profiles?" with Remove (E:108-109) and "Disabling Bambu PETG HF removes Black PETG and its
  2 profiles" with Disable (C:177-178). Fix: E's frame fixes the pair of buttons for a
  confirmation.

### The whole

- **H31. The Send step's lines have no order.** S adds a line under the menu, the blue line,
  the amber lines and the plate-clear line (S:69-98); O adds a grey line under the Send
  button and four refusals and warnings (O:103-105, O:124-129). A believed model of another
  nozzle that is not connected shows several at once, and no spec says which stand. Fix: S
  owns one ordered table of the Send step's lines, with O's rows in it.
- **H32. The top document has no map of the seams.** T:492-493 says each spec is "written,
  reviewed and approved alone"; M1 to M11 show they cannot be. Fix: when the specs are
  corrected, T gains a short section naming, for each shared thing (the configuration's
  shape, the configuration area's sections, a profile's form, the plate's printer profile,
  the printer's states in the choice, the connector's one upgrade), the spec that owns it.
- **H33. Story 3 and the recommended choice on nozzle kinds.** G:292-298 recommends that a
  saved value "holds for the plate's nozzle kind and the other kind keeps the parent's". A
  user who saves "Low fan" on a High Flow nozzle gives the group a profile of that name that
  prints with the parent's fan on a standard nozzle, and the second user is told only on the
  Profiles screen. Fix: G's choice says what the second user sees on the main screen under
  each option.

## Notes

- **N1.** S:245-247 says the serial number "leaves the state bucket and the relay's memory";
  S:238 keeps its first three and last four characters in the relay's memory and the page
  shows "Serial number ending in 4F2A" (S:127-128). The owner's words are "do not live on
  the server" (F:38-39). The sentence at S:245 should say what is still held.
- **N2.** Sd:227-228: at the upgrade a printer keeps "the printer object's name as today's
  rule makes it", which comes from the printer (S:359). Y:319-321 asks that no printer's
  name be built from its serial number. S should say whether today's name carries serial
  characters.
- **N3.** Sd:69-70 ("the report `errors` leaves it out") names a report Y:93-94 retires.
- **N4.** Yd:30-34: a hosted front server with no Sentry address does not start. That sits
  beside "Sentry failing never fails the work" (Y:50); the spec should say the first is a
  setting's check at a deploy and the second is about Sentry at run time.
- **N5.** O:99-100 says "the people who run PenguinSlicer"; the shared word is "the people
  who run the service"; the product's sentence says "the PenguinSlicer team" (Y:68-69).
  Od:241 gives the rule; the brief's shared words should carry it.
- **N6.** Sd:24-28: a new plate takes the printer the user last sent to. A user who sent
  once to a small printer at a home lays out every later plate on its plate. A felt
  default; listed below.
- **N7.** C:148-149 opens a stored plate "on the first filament that fits"; E:194-197
  replaces a removed filament "by the first filament". One rule would do.
- **N8.** Story 1 also rests on an item T leaves outside the specs: whether a person outside
  the owner's Onshape account can approve the app (T:19-21, T:524).

## The owner's choices across the set

**Choices the specs leave to the owner (seven).**

| Spec | The choice | Recommended there |
|---|---|---|
| S:305-330 | Who may send to a printer at someone's home | No limit, the place named at the press |
| E:310-331 | Put back on each save of the history | Put back |
| C:310-332 | Whether process profiles are enabled one by one | They follow the printer |
| G:275-300 | One value of a filament setting, or one for each nozzle kind | One for each kind |
| O:311-331 | Two-nozzle models | Slicing only |
| O:333-348 | Sending to a model not yet seen | Send, with the paragraph on the page |
| O:350-366 | Fault sentences for the X1, P1 and A1 | The code alone |

Y:313-315 says "None".

**Decisions a writer took that a user would feel and the owner did not make.** Those marked
P should be put to the owner, each in a section of its spec with its backing.

| | Decision | Where | Put to the owner |
|---|---|---|---|
| P1 | The printer a plate is sliced for is chosen only at the Send step, after a first slice, and a new plate starts on the printer last sent to | S:55-59, S:63-67, N6 | Yes: the owner said the Send step is where a user says which printer (F:26-27), and did not say what happens when the printers' plates differ in size or a group only downloads |
| P2 | Disabling a catalog filament removes the group's filaments on it and their profiles | C:177-178 | Yes, unless M6 removes the case |
| P3 | No nozzle temperature is refused; a line under the field is the only warning, up to Orca's 1,500 °C | G:250-254 | Yes: a typing mistake reaches a printer |
| P4 | A link to the printers' screen from the printer details | S:129-130 | Yes: it is a second way into configuration (H15) |
| P5 | Adding, renaming and removing printers are not in the history | Sd:88-91 | Yes (H16) |
| P6 | The first printer of a believed model sends no mail | Y:315, O:217-219 | Yes (H11) |
| P7 | A profile is changed only by slicing a plate with it in advanced settings; there is no screen that edits one | G:139-140 | Yes, with M4 |
| | The printer-status icon reads "2 of 3 free" and "None free" | S:109-114 | No: goes to the mockup round |
| | The gear replaces the reload glyph | E:49-51 | No: mockup round |
| | A printer is added only while it is on and its printer connector reaches it | S:158-161 | No, but say it in "What the owner must do" for the house printers |
| | Remove is off while a print is going | S:204-206 | No |
| | Someone else's change never makes a sliced plate slice again; the user's own does | E:187-191 | No |
| | Save again replaces the other user's change to the same item | E:139-141, E:296-297 | No: E names it as a risk |
| | A printer profile is offered only if a one-off slice succeeds | C:118-123 | No, but T:44-45 ("Every ... profile it ships becomes available") should carry the condition |
| | A filament that does not fit stays in the Filament menu, greyed | C:142-145 | No: mockup round |
| | The Developer Mode paragraph above the add fields every time | O:80-85 | No: mockup round |
| | 30 Sentry errors a day, and nothing sent for a client that is not signed in | Y:107-127 | No |
| | The log's reports of errors and of slices near a limit are retired | Y:91-94 | No, but name it in "What the owner must do" as a change to the regular look |

## The three stories, end to end

**1. A new group with a P1S signs in, sets up, pairs, adds its printer, slices and sends.**

1. Signs in and gets the built-in default: H2S, 0.6 mm High Flow, three filaments (E:166-168).
   Works, if a person outside the owner's Onshape account can approve the app (N8).
2. Opens the gear, Printers, pairs a printer connector with a code and a name (S:145-151).
   Works.
3. Adds the printer. O's paragraph on Developer Mode sits above the fields (O:80-85); the
   words beside the fields are the H2S's with a link to the guide (S:154-156, O:87-89).
   S's screen shows neither of O's additions yet. The printer is added once connected.
4. **Breaks (H1):** the model arrives as "P1S" or "Bambu Lab P1S"; C's selection needs the
   second.
5. **Breaks (M11):** nothing puts the P1S's printer profile into the configuration. E's
   story has the user add it by hand; C has no such control.
6. **Breaks (M4):** Structural, Draft and the third profile of the default name H2S 0.6 mm
   process profiles and have no form for the P1S. The Settings step says "None of this
   group's filaments fits Shop P1S. Enable one in the configuration." (C:146-147) while the
   filaments are enabled. No screen gives a profile a form.
7. If the user instead ticks a new catalog filament (C:172-174), its "Standard" profile
   slices. That is the only path that works, and no spec tells the user to take it.
8. **Breaks (M5):** the plate is drawn 340 mm wide by E's rule (the first printer profile,
   the H2S) and 256 mm by S's (the group's first printer).
9. Slices, with the nozzle flow "standard" (Cd:227-228). Works once 4 to 8 are settled.
10. Sends. One printer, so no menu; O's grey line under Send (O:103-105); the storage card
    is checked (O:127); the reports are merged. Works on paper, all believed.
11. Afterwards: the owner is not mailed about the new model (H11) and is mailed about its
    unknown fields as faults (H12).

**2. FRC Team 6238, a printer connector at the shop and one at a house; the user changes
printer at the Send step.**

1. The deploy turns the paired printer into "Printer connector" and its printer; the owner
   restarts the printer connector once (S:264-274). **Breaks (M10)** if O's and Y's connector
   changes ship apart.
2. A second printer connector is paired at the house and its printer added. Works.
3. A plate sliced for Shop H2S; the shop is busy; the blue line offers a free printer that
   takes the plate as it is (S:69-72). Works for a second H2S with the same nozzle: the same
   sliced plate is sent.
4. The user picks "Alex's X1C". The page checks the fit and offers "Slice for Alex's X1C"
   (S:80). **Breaks (M4):** Structural has no form for the X1 Carbon, so the entry is greyed
   with "Structural is not set up for Alex's X1C." (S:82), and nothing sets it up.
5. **Breaks (M3):** if Structural prints with a group's filament profile, its parent is an
   H2S filament profile and it has no form there either.
6. **Breaks (M8):** if the X1C has not reported its nozzle, S greys it; if its model is not
   known, O lets it be chosen for download.
7. If the form exists: Preview slices again. Which configuration that slice reads is not
   said (H8). Back at Send, O's grey line for a believed model, the plate-clear line naming
   "Alex's house" and any amber line stack with no order (H31).
8. The send carries the printer's id; the relay refuses a plate of another model (O:126).
   Works. The next new plate of this user starts on Alex's X1C (N6).

**3. A user saves a cooler-fan PETG as the group's profile; another user slices with it for
a different printer.**

1. Advanced settings, the Filament tab, the fan setting, Save as profile, "Low fan"
   (G:92-118). Works on the screen.
2. **Breaks (M1):** the page writes format 1's profile shape and `filament_profiles`, which
   E's save refuses.
3. **Breaks (M7):** the save waits on the slice service's check, which E's contract text
   says the front server does not make; when another user saved first, G rebuilds silently
   and E forbids that.
4. The second user's page reads the configuration at a step move and offers "Low fan"
   (E:182-186). Works.
5. A different printer of the same model and another nozzle flow: under G's recommendation
   the fan value saved on High Flow does not apply on standard (H33), and the profile's
   process profile does not fit the other nozzle, so it has no form (M4).
6. A different model: **breaks (M3)**, the parent is one printer's filament profile.
7. At Send the spool is preselected as for the parent (G:182-186); G names the backlog
   entries. Works as designed.
8. The slice job's line to Sentry carries the typed name "PETG Low fan" (M12).

## Weight on the main screen and the header

Everything the six specs add outside advanced settings and the configuration area:

| Where | What | Spec | When it shows |
|---|---|---|---|
| Header | The gear in place of the reload glyph; a second button beside the group's name for a user in several groups outside Onshape | E:49-59 | Always; the second only for such a user |
| Header | "Config: PenguinSlicer default" | E:166-167 | A group that never saved |
| Header, icon | "2 of 3 free", "None free", a badge for any printer's news | S:106-119 | Several printers |
| Printer details | A row for each printer; the link Printers | S:124-130 | Several printers; the link always |
| Layout step | "For Shop H2S" on the line of figures | S:55-56 | Always, with a printer |
| Layout step | "Laid out for Alex's X1C, chosen on the Send step." and Go back | S:81 | After Lay out for |
| Layout step | "... is no longer in the configuration." / "The plate is now laid out for ..." | E:197-199 | A printer profile removed |
| Settings step | A greyed filament with "Not for this printer" and a tooltip | C:142-145 | A filament that does not fit |
| Settings step | "None of this group's filaments fits Shop H2S. Enable one in the configuration." | C:146-147 | No filament fits |
| Settings step | "(filament)" on lines of the changes box | G:61-64 | Filament changes |
| Send step | The row Printer, a menu with each printer's state | S:63-67 | Two or more printers |
| Send step | The blue line and Choose | S:69-72 | Chosen printer busy, another free |
| Send step | A line under the menu and the button Slice for or Lay out for | S:76-82 | Another model or nozzle chosen |
| Send step | The printer connector named in the amber lines and the plate-clear line | S:87-98 | Not connected; more than one printer connector |
| Send step | The printer named on the print card | S:100 | After Send |
| Send step | A grey line under the Send button | O:103-105 | Every send to a believed model, until it is seen |
| Send step | "Download only" on a row, and one line of why | O:109-117 | A printer that cannot be sent to |
| Send step | Three refusals and one amber warning | O:124-129 | Another model, no card, card not writable, signed commands |

Count: for a group with one H2S, two permanent changes (the gear for the reload glyph, the
printer's name on the Layout step's line of figures). For a group with one printer of a
believed model, one more on every send (O's grey line). For a group with several printers,
one permanent row on the Send step and new words on the icon. Everything else, about
twelve lines, shows only in its case. That meets "least weight on the main screen" (F:59-60)
with three reservations: the Settings step's message at C:146-147 is what every new group
with another printer meets first (story 1, step 6), so it is not rare until M4 is fixed;
the Send step's conditional lines can stack with no order (H31); and Y adds nothing.

## The four lenses, for the set

- **Lens 1, the set agrees with itself:** M1 to M9, M12, H1 to H8, H15 to H30.
- **Lens 2, nothing assumed beyond the prerequisites:** each spec defines its terms at the
  top. The exceptions are terms a spec uses in another spec's sense without saying so:
  "printer profile" in E (M2), "recipe" outside E (H22), "standing" in O beside "standing
  failure" in Y and "standing requirement" in T.
- **Lens 3, the facts that matter, in prose:** pass for the six specs; the figures sit in
  the details files. C:64-92 is dense with counts but each supports a conclusion.
- **Lens 4, each thing explained once:** the mechanisms explained in two specs with no
  owner named are a profile's form for a printer profile (E, C, S, G: M4), a save that meets
  a newer document (E, G: M7), an entry lost from the catalog or dropped from the offered
  list (C, G: M9), the printer's states in the choice (S, O, C: M8) and the upgrade of the
  printer connector (S, O, Y: M10). T's list of specs (T:490-512) is the set's only map and
  names no owner at that level (H32).
