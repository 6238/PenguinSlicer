# Adversarial review: the wider profile catalog

Reviewed on Wed 2026-12-16:
[the spec](../../../specs/2026-12-15-wider-profile-catalog-design.md) (352 lines, inside the
400 the owner allows),
[its details](../../../specs/2026-12-15-wider-profile-catalog-design-details.md) and
[the research note](../../../research/2026-12-15-how-orca-presents-profiles.md).

"Spec" below is the `-design.md` file, "details" the `-design-details.md` file, "note" the
research note. Line numbers are of those files as read on that day.

## How the figures were checked

Every figure was counted again from the installed Orca 2.4.2 profile files
(`slice/tools/orca/squashfs-root/resources/profiles/BBL` and `OrcaFilamentLibrary`, read
only), with a script that indexes by `name`, walks `inherits` and keeps the instantiable
files of the BBL tree, as `flatten_orca_profiles.py` does. Orca was not run. Two lines of
Orca's `Plater.cpp` at the tag v2.4.2 were read on the web, and
`print_options_with_variant` in the pinned `PrintConfig.cpp`.

**Figures that hold** (no finding): 63 machine files, 48 instantiable, 12 models with four
nozzle sizes each; the four groups of `printer_extruder_variant` (8, 28, 8, 4); 78 printer
profiles (ten models with 7, the A1 and A1 mini with 4); every 0.2 mm profile but the A1
family's lists a High Flow variant; 2,198 filament files, 1,997 instantiable, each with a
non-empty `compatible_printers` naming only machine profiles of the tree and no condition;
variant lists 1,048, 769 and 180; inheritance depth 3 to 5; 233 aliases matching 233
`filament_id`s one to one; 1 to 34 profiles an alias, 42 with one, `Bambu PC` with 34; the
12 brands and 35 materials with every count given; aliases fitting each model (H2S 109,
P1S and X1 Carbon 220, P2S 100 and the rest); the H2S's 82 with a High Flow form and 27
without, all addnorth; 243 process files, 198 instantiable, 49 names, 29 or 16 a model, 3
to 10 a machine profile, 169, 27 and 2 by the number of models fitted; process profiles
whose High Flow value differs (H2S 5 of 16 with the five names given, H2D and H2D Pro 9,
P2S 8, X2D 15, the A1, P1 and X1 families none); outer wall 120 and 500 mm/s in `0.30mm
Standard @BBL H2S 0.6 nozzle`; 12 files with `renamed_from` (11 filament, 1 process); the
grouped sizes (filaments 233 files, 5.77 MB, largest 109,615 bytes, median 15,992;
printers 12 files, 611 kB, largest 104 kB; processes 198 files, 1.49 MB); one flattened
file a profile 2,243 files and 16.1 MB; the stored table 374,754 bytes.

**The rule that one printer profile maps to exactly one profile of each filament holds:**
for no machine profile do two filament profiles of one alias, or two process profiles of
one name, list it. Each machine profile's `default_print_profile` fits both of its flows.

## Findings: must fix before the owner reads it

### M1. Nobody owns what a configuration profile slices with on another printer profile

- Spec lines 37 to 39 (the problem: "The owner's 0.4 mm standard nozzle ... cannot be
  sliced for"), 172 to 176, 284 to 286.
- **What is wrong.** The built-in default's configuration profiles each name one process
  profile of the 0.6 mm nozzle (`contracts/examples/configuration-default.json`: every
  profile has `"printer": "Bambu Lab H2S 0.6 nozzle"`). When the owner fits the 0.4 mm
  standard nozzle, the printer selects another printer profile, and nothing in this spec
  says what Structural or Draft slice with there, or what the Profile menu shows. The spec
  defines a process profile only for a filament made by ticking a row ("Standard", Orca's
  default process profile). It asks
  [group profiles](../../../specs/2026-12-15-group-profiles-design.md) for "a configuration
  profile naming a process profile for each printer profile it is used on", while
  [editing a group's configuration](../../../specs/2026-12-15-editing-a-groups-configuration-design.md)
  line 285 asks this spec for "the rule giving a profile its recipe on a newly added
  printer profile" and its line 173 says the wider profile catalog "works out" the
  matching catalog profiles. Each spec hands the rule to another. The plan's backlog entry
  "Nozzle options" names the same need ("the four PETG configuration profiles are on
  0.6 mm process profiles and need their 0.4 mm forms").
- **Fix.** Settle with the other two writers who owns the rule and write it in one spec.
  If it is this one: state the rule (for example the process profile of the same name
  before " @" when one fits, 49 names exist; otherwise the configuration profile is not
  offered on that printer profile), what the Profile menu shows for a configuration
  profile with no process profile for the printer profile in use, and what the built-in
  default holds for the H2S's seven printer profiles.

### M2. The spec and editing a group's configuration describe different designs

- Spec lines 17 to 19, 94 to 112, 153 to 155, 183 to 189; the editing spec's lines 38 to
  39, 170 to 178, 217 to 219, 284 to 287.
- **What is wrong.** Three disagreements the owner will meet reading both:
  1. *One name, two things.* Here a printer profile is an Orca printer profile with a
     nozzle flow ("Bambu Lab H2S, 0.6 mm High Flow nozzle"). There it is "Orca's profile
     for one printer model with one nozzle (Bambu Lab H2S 0.6 nozzle)", with no flow.
  2. *How a printer profile comes to be used.* Here a printer selects it from its report,
     no screen asks, and the configuration holds only those "for download". There the
     configuration holds an ordered list of printer profiles that a user adds by hand
     ("adding Bambu Lab X1 Carbon 0.4 nozzle, Save"), and a plate is laid out for the
     first.
  3. *The screen's name.* Here "Profiles" with three tabs. There the "Slicer profiles"
     section.
- **Fix.** Agree the term, the model and the screen's name with that spec's writer, and
  change whichever spec loses. This spec owns "which printer profile a printer's model and
  nozzle select", so its model should win for a group with printers; the editing spec
  then keeps only the printer profiles for download.

### M3. A filament with no High Flow form is hidden, where Orca would slice it

- Spec lines 79 to 84, 142 to 145; details lines 86 to 92; note lines 105 to 111.
- **What is wrong.** The spec says it follows Orca, and the note records Orca's rule: a
  filament fits a printer profile when its list of printers names it. The design adds a
  second condition, that the filament profile's own variant list holds the nozzle's flow.
  That is the code's rule of today for the 27 addnorth filaments, but widened it costs far
  more than the spec's one sentence says. Counted: on a P1S with a 0.4 mm High Flow nozzle
  134 of 219 catalog filaments are left, on an X1 Carbon 133 of 219. The 85 that go
  include Generic PLA, Generic PETG, Generic ABS, Generic ASA, Generic TPU and Generic
  PA, with 19 of Polymaker's, 14 of COEX 3D's and 8 of Overture's. The spec gives only
  the any-nozzle totals (220). What Orca does with such a filament on a High Flow nozzle
  is not stated; the build script's comment says the values "silently resolve to index
  0", the standard ones, which is an assumption about Orca not marked seen or believed.
  Whether a user of a High Flow P1S may slice Generic PLA with its standard values is a
  trade-off that user feels, made here without being shown.
- **Fix.** State the rule as PenguinSlicer's own, with the per-printer-profile figures.
  Mark Orca's handling of a missing variant as believed, with its source and the check
  that would show it (one slice). Either give the owner the choice (refuse as designed,
  or slice with the standard values and say so on the row) in its own section, or say
  why it is not a choice.

### M4. Two different states read the same on screen, and a lost entry is designed only for filaments

- Spec lines 127 to 129, 179 to 181, 148 to 149, 345 to 346; details lines 200 to 201.
- **What is wrong.**
  1. "No longer offered" marks a filament off the offered list that still slices.
     "PenguinSlicer no longer offers this filament." marks a lost one that cannot slice.
     A user cannot tell which of the two can still print. The spec's own terms keep
     "offered" for the list and "lost" for the catalog, and the second sentence breaks
     that.
  2. The spec owns "a configuration that names an entry the catalog or the list has
     lost", and says what a user sees only for a catalog filament on the Filaments tab.
     Not said: a lost process profile named by a configuration profile (what the Profile
     menu and the Print settings tab show, and what the user does about it); a lost
     printer profile enabled for download; whether a lost filament stays in the Filament
     menu greyed or leaves it; whether the user is told when a stored plate moves to
     another filament (the editing spec's line 195 has a notification for the like case).
- **Fix.** Give the two states words that cannot be confused (the lost one says what the
  user can no longer do: "Bambu PETG HF can no longer be sliced. Enable another filament
  and disable this one."). Add one short list: for each kind of entry (printer profile,
  catalog filament, process profile) and each state (off the list, lost), where it is
  marked and what the user does.

## Findings: should fix

### S1. "Orca 2.4.2 treats a printer that reports no flow as standard" is half of what Orca does

- Spec lines 97 to 99, 296 to 298; details lines 69 to 73, 150 to 151 and the assumptions
  table rows 4 and 5; note lines 130 to 134.
- **Evidence.** `Plater.cpp` at v2.4.2, lines 1357 to 1368: the flow starts as standard and
  is changed only when the printer supports flow types. Where the printer supports them
  and a nozzle's flow is unset, Orca shows a warning asking for the nozzle types to be set
  and does not sync. So "does not support flow types" is standard in Orca, and "supports
  them, flow not read" is a refusal to guess. The relay's own table says the same of the
  printer's bits (`printer_reading.py` line 595: "Clear, they say nothing; never
  standard"). The spec and the note fold both into "reports no flow selects standard".
- **What follows.** A High Flow H2S whose flow the relay does not read is sliced as
  standard, with no word to the user and no way to correct it ("No screen asks for a
  printer's nozzle"). And the details' row 5 is wrong about the result: printer delivery's
  check skips a flow either side lacks (`plate_fit.py` lines 82 to 86), so that plate is
  not "refused at Send"; it prints.
- **Fix.** Correct the note and the spec. Say in the spec that a flow not reported is
  PenguinSlicer's choice of standard, and show it on the Printers tab ("nozzle flow not
  reported, sliced as standard"). Correct row 5.

### S2. A 0.2 mm nozzle that reports High Flow is refused at every send

- Spec lines 97 to 99 and 214 to 215.
- **What is wrong.** The page selects the standard profile for a 0.2 mm nozzle whatever
  flow is reported, the sliced file then needs "standard", and printer delivery's check,
  which "stays", refuses a plate whose flow differs from the printer's. Whether a printer
  ever reports High Flow for a 0.2 mm nozzle is not known; Orca's rule exists because
  something does.
- **Fix.** Say what the sliced file of a 0.2 mm plate needs (no flow, so the check
  compares the diameter only), or state the case as believed never to arise, with what
  follows.

### S3. The one-off slice cannot run as written on 12 printer profiles, and the rule for two-nozzle models is missing

- Details lines 132 to 140, the assumptions table row 2; spec lines 116 to 123, 292 to 295.
- **Evidence.** The alias `Generic PLA` has no profile for the High Flow forms of the
  P1S, X1, X1 Carbon and X1E (12 printer profiles). Twenty aliases fit all 78, among them
  `Generic PLA High Speed` and `Bambu PLA Basic`.
- **Two-nozzle models.** The spec says a printer profile is offered when its slice
  succeeds and names the nozzle sliced for, and also that the H2D's, H2D Pro's and X2D's
  are "not offered" until which nozzle prints is seen. Both nozzles have one diameter, so
  the first test passes without settling the second. Nothing says who decides, what plate
  the Layout step draws (the table of settings gives `printable_area` only, 350 mm for
  the H2D where one nozzle reaches 325), or which extruder's type the fit uses on the X2D:
  the flows rule reads `extruder_type[0]` (Direct Drive), the fit rule "the printing
  extruder", and 29 filament profiles that name the X2D have no Bowden variant. The
  assumptions row cites `master_extruder_id` 2; the X2D's is 1.
- **Fix.** Name a filament that fits all 78. For the three two-nozzle models either leave
  them out of this work in one sentence (12 models become 9 offered, 21 printer profiles
  wait), or state the test that offers them and the usable area the page draws.

### S4. The High Flow speeds: a choice made for the owner, resting on an unverified later Orca

- Spec lines 85 to 92, 195 to 196.
- **What is wrong.** The spec leaves five of the H2S's process profiles at the standard
  nozzle's speeds "until a later Orca is taken". The plan's backlog entry "Profiles for
  the real printer" says the opposite direction was set ("the real profiles must print at
  the High Flow speeds") and that Orca 2.5's handling "is not verified, since nobody has
  sliced with Orca 2.5 here". The slice service assembles the process profile itself and
  knows the flow, so it could write the High Flow value; the spec does not say why it
  does not. The user reads a line about it on the Print settings tab, so it is a
  trade-off a user feels.
- **Fix.** Link the backlog entry and say this work leaves it there, or make it an
  owner's choice with the two options. Drop the implication that a later Orca fixes it,
  or mark it believed.

### S5. The offered list: its form copies the catalog's index, and its costs are not named

- Spec lines 114 to 132, 212 to 213; details lines 163 to 178.
- **What is wrong.**
  1. *The form.* The file lists all 510 entries (78, 234, 198), every one of which the
     catalog's index already holds. The only knowledge of its own is `left_out`. A list
     of what is not offered, each with its reason, holds the same knowledge in a few
     lines and cannot drift from the catalog.
  2. *The work it does.* The slice service does not refuse by it and no save is checked
     against it (rightly: the details' adversary list says so). So it only shortens the
     Profiles screen's lists. For that it adds a third state a user must read ("No
     longer offered" but usable), and two steps for the people who run the service at
     every Orca version: the 78 slices by hand, and a pull request naming every new
     entry before any group can enable it. The writers' brief asks that such steps be
     named as such; the spec mentions them in passing.
  3. *A contradiction.* Spec line 212: "The slice service does not read the offered
     list." Details line 177: "The slice service reads it at start and marks each
     catalog entry `offered`."
- **Fix.** Say in one sentence what the list is for (keeping an entry known to print
  badly, or not yet tried, out of the lists). Consider the exclusion form, under which a
  later Orca's new entries are offered unless left out; if new entries must wait for a
  person, say that this is the reason for the full list. Name the two steps under "What
  the owner must do" or a heading of their own as costs. Reword line 212 to "does not
  refuse by the offered list". Say that a slice service whose offered list names an entry
  the catalog lacks does not start, and that the fast suite checks the checked-in list
  against the checked-in index.

### S6. Figures that do not hold

- Spec line 223, "158 files, 1.38 MB": 158 files is right, and they hold 1,116,482 bytes
  (1.12 MB). 1.38 is near the disk blocks used, while the 7.9 MB beside it is bytes.
  Measured alike the catalog grows seven times, not "about six" (line 299).
- Spec line 223, "443 files": 12 + 233 + 198 leaves out the index, the G-Flex file and
  the offered list, which the 158 of today counts. Like for like it is 445, and 446 with
  the offered list. Line 232 says 233 filament files where line 73 says 234 catalog
  filaments.
- Spec line 226 and details lines 268 to 269, "about 270 kB, about 13 kB compressed
  (measured for the aliases: 262,918 bytes, 12,517 compressed)": in the shape the details
  fix (`fits` as a list of `{"printer", "nozzle_flow"}`), the aliases alone are 729,502
  bytes and 16,610 compressed; with the process profiles 769,703 and 17,928. Fits given
  as machine names only come to 296 kB. The uncompressed size matters here, since the
  spec's own reason for reading less is the page's memory.
- Spec line 225, "about 300 kB, about 35 kB compressed, for a group with two printer
  profiles": the details give format 2 (about 150 kB) and no size for the entries answer,
  so the figure has nothing behind it.
- Spec lines 38 to 39, "every nozzle but the 0.6 mm High Flow one is refused every
  send": true under the built-in default. A hand-written configuration may name the H2S
  0.4 or 0.8 mm profile, which the catalog holds as High Flow
  (`contracts/sliced-file.md` line 122 gives that example). What is always refused is
  every standard nozzle.
- Spec line 161, "12 enabled of 109 for your printers": for the built-in default's one
  printer profile (H2S, 0.6 mm High Flow) the count is 82. 109 needs a standard nozzle
  among the group's printers. Say which group the example is.

### S7. "With the colour Orca gives it": Orca gives none

- Spec line 173; details lines 192 to 193.
- **Evidence.** Of the 1,997 filament profiles, 1,970 have no `default_filament_colour`
  and 27 hold an empty text. Every filament made by ticking a row gets the grey
  `#9aa0a6`.
- **Fix.** Say the filament starts grey and the colour is set on the configuration's edit
  screens, or name another source of the colour.

### S8. A plate of before for the H2S's 0.2 mm nozzle is refused after the deploy

- Spec lines 245 to 248; details lines 219, 246 to 248.
- **What is wrong.** The catalog of today holds "Bambu Lab H2S 0.2 nozzle" as High Flow,
  with 36 filament profiles. In the wider catalog a 0.2 mm profile is standard only, and
  a plate configuration with no `nozzle_flow` means High Flow, so an older page's plate
  for that nozzle (a hand-written configuration may name it) is refused as an unknown
  printer. Format 1 must also "answer exactly today's table", whose 0.2 mm entries the
  new fit rule no longer produces.
- **Fix.** Make a left-out flow mean standard for a 0.2 mm profile, and say how format 1
  is produced (a kept copy of the table of today is the simplest).

### S9. Terms that describe the code of today, or are not given

- Spec lines 26 to 27: a configuration profile is defined as "a name, a filament profile,
  a process profile and replaced settings", which is its shape before this work. Under
  the design it names a process profile for each printer profile, and its filament names
  a catalog filament (lines 277 to 278, 284 to 285).
- Spec line 48, "the own filament profiles", and "G-Flex PETG" (line 73): not defined on
  the page. One sentence each.
- "The table of settings" (first at line 204) is used throughout and never said to be
  what it is.
- Spec lines 102 to 107 give two cases where a printer selects nothing; the details
  (lines 153 to 154, 204 to 206) have a third, a model reporting a flow it has no profile
  for, with its own sentence. Add it to the spec.

## Findings: notes

- **N1. Orca's source.** Details line 70 quotes a comment of `Plater.cpp` word for word
  ("hack code, only use standard flow for 0.2"; it is line 1365 at v2.4.2). The note
  paraphrases it, which is the repository's rule; do the same in the details. Nothing
  else in the three files is Orca's code: the note's quoted screen texts are short facts
  about what Orca shows, and none of the spec's own screen words repeats Orca's
  ("Enabled" and "Not enabled" against Orca's "Checked" and "Unchecked", a different
  search prompt). The details' row "Upstream code: none copied" speaks of code. The
  catalog itself is Orca's profile data, transformed, and grows from 157 to 2,243
  profiles; that practice predates this design and is not changed by it, and the row
  could say so in a clause.
- **N2. The owner's choice** (spec lines 310 to 332) has what it is, the code of today,
  the figures, both options with cost and what a user sees, a recommendation and what is
  not known. Two small gaps: under option A the tab has nothing to do but be read, so say
  why it exists (the line about slowed speeds is the only reason given); and the choice
  touches M1, since option B decides which process profiles a recipe rule may pick from.
- **N3. The slice service's start.** It now assembles 2,243 profiles and 198 process
  profiles' values at each start, and every deploy restarts it. The details ask for the
  memory to be measured; ask for the start time too, against the standing requirement
  "Deploys".
- **N4. Two requests where there was one.** The main screen reads format 2 and then the
  catalog entries. Say what it shows when the second fails (as the table failing does
  today, presumably).
- **N5. Orca's idea 10** (start a new printer's filaments from its maker's defaults) and
  idea 9 (a menu ends with the way to change it) are not taken. The spec gives the
  reason for 9 (one entry point) and for 10 ("a group's filaments follow its spools"),
  both sound. A group whose first printer is an A1 still starts with the built-in
  default's three filaments; the spec could say whether each fits an A1.
- **N6. The `lost` names** in the entries answer repeat what the client asked, and the
  page writes them to the log. Bound each name's length at the route (the body limit
  bounds the whole, not one name).

## Dispositions: the nine standing lenses

1. **Identity and entities.** Findings M2 (a printer profile is two different things in
   two specs). Otherwise pass: the spec has "New entities and identifiers", the printer
   profile travels as two fields, the alias is Orca's and matches `filament_id` one to
   one (counted), the rename story is given and `renamed_from` is counted correctly at 12.
2. **Single source of knowledge.** Finding S5 (the offered list restates the index).
   Checked and passed: process values move from a stored copy to one worked out from the
   catalog; the printer-profile mapping lives in one function; the flow words are the
   sliced file's.
3. **State and caching.** Pass, with S5's two manual steps at each Orca version. The
   design adds no store: the catalog and the list are files of the repository, what a
   group enabled is in its configuration (the editing spec's), and the slice service's
   values are rebuilt at start. Two users saving at once is the editing spec's.
4. **Config, secrets and environment.** Pass with one gap (S5: say the slice service
   does not start on an offered list that names a missing entry). No new secret, setting
   or environment variable.
5. **Layering and placement.** Findings M1 (the recipe rule has no owner). Checked and
   passed: the slice service stays the authority on fit, printer delivery on the nozzle
   at Send, the front server passes bytes through behind the sign-in, as the table's
   route does.
6. **Succession.** Finding S8 (format 1 and the 0.2 mm entries). Otherwise pass: format 1
   has a sunset of one release, and the details list the code, tests, contracts and
   documents that change.
7. **Vocabulary and naming.** Findings M4 (two states, near-identical words), M2, S9.
   Checked: no "student", "mentor" or "team" in any sentence a user reads; no
   contraction; sentences name the actor. "Print settings" for process profiles is a
   stated mapping.
8. **Security invariants.** Pass, security-neutral as the spec says. Checked: nothing of
   a printer's serial number, address or access code is touched; the two page lines hold
   a group, profile names, a printer's id, model and nozzle; the new routes are signed
   in and bounded (note N6); no mechanism defends against the owner or a user of the
   same group, and the details say why the list is not enforced.
9. **Proportionality.** Finding S5 (the "No longer offered" state and the two steps for
   the people who run the service, to be named as costs). The 78 one-off slices are
   worth their cost: nothing has sliced for 77 of the 78 printer profiles. The 256 kB
   file-size test and the entries route's limits are cheap and stop real things.

## Dispositions: the four lenses of a document a person reads

- **Lens 1, the set agrees with itself.** Findings: S5 (reads the list or not), S6 (233
  and 234 filament files, 443 files, 1.38 MB, 270 kB), S9 (two and three cases of
  selecting nothing), S1 (the note and the source), M2 (against the editing spec).
- **Lens 2, nothing assumed.** Findings: S9 (own filament profile, G-Flex PETG, the
  table of settings).
- **Lens 3, the facts that matter.** Mostly pass: the figures carry conclusions and the
  counts sit in the details. Findings: M3 (the per-printer-profile cost of the fit rule
  is missing), S6 (a figure with nothing behind it). Lines 73 to 76 pile up brand and
  material counts the screen's design does not use; one sentence and the link would do.
- **Lens 4, each thing explained once.** Pass: the configuration area's frame, saving
  and the printers are linked, not restated. The mapping of printer to printer profile
  is explained here and assumed by the others, as the ownership table says.

## The owner's direction

- Uncommon operations off the main screen: pass. The main screen gains only a greyed
  row and one sentence; the Filament menu has no link to the screen.
- A dozen entries searched from a much larger set: pass in form (search by word, three
  filters, enabled first, a count), with M3 deciding how large the set is on a High Flow
  nozzle.
- Ideas from Orca, by an agent's reading: pass. The four ideas of the Filaments tab, the
  model-then-nozzle choice and "no list for process profiles" are each in the note; S1
  is the one place the note misreports the source.
- No very large files: pass, largest about 110 kB, with a test.
- All of Orca's Bambu Lab profiles, standard and High Flow: pass for the catalog; the
  two-nozzle models' 21 printer profiles wait (S3).
