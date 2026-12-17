# Second check of the six specs as one set

Written Tue 2026-12-15 17:13 PT, after the six specs were revised to
[the rulings](../rulings-after-review.md). It follows
[the first whole-set review](whole-set-review.md) and uses its three stories as the test.
The reviewer wrote none of the specs and edited none.

Letters, as in the rulings: **S** [several printers](../../../specs/2026-12-15-several-printers-design.md)
([details](../../../specs/2026-12-15-several-printers-design-details.md)),
**E** [editing a group's configuration](../../../specs/2026-12-15-editing-a-groups-configuration-design.md)
([details](../../../specs/2026-12-15-editing-a-groups-configuration-design-details.md)),
**C** [wider profile catalog](../../../specs/2026-12-15-wider-profile-catalog-design.md)
([details](../../../specs/2026-12-15-wider-profile-catalog-design-details.md)),
**G** [group profiles](../../../specs/2026-12-15-group-profiles-design.md)
([details](../../../specs/2026-12-15-group-profiles-design-details.md)),
**O** [other Bambu Lab models](../../../specs/2026-12-15-other-bambu-models-design.md)
([details](../../../specs/2026-12-15-other-bambu-models-design-details.md)),
**Y** [Sentry](../../../specs/2026-12-15-sentry-design.md)
([details](../../../specs/2026-12-15-sentry-design-details.md)), and the **top document**,
[Before other groups use PenguinSlicer](../../../plans/2026-12-15-before-other-groups.md).
"S 85" is line 85 of S's spec file; "S details 45" is line 45 of its details file. Line
numbers are those of the files as they stood at the time above.

## Short answer

The set now shares one model. Rulings 1 to 7, 9 and 11 to 13 hold in the spec files. Four
meeting points still disagree badly enough that a builder, or the owner reading two specs
side by side, would be stopped: the field names G writes into E's document, S's table of a
printer's states against O's and C's words, the name of the Sentry error for a model not
yet seen, and the top document, which does not name the one printer connector release.

Counts: 4 must fix, 21 should fix, 9 notes. All three stories reach a print through the
spec files; each has one seam listed under [The three stories](#the-three-stories-end-to-end).

No spec file or details file still shows or sends a serial number's last characters or a
printer's IP address on a page, in a sentence or to Sentry. S details 179, 298 and 301
retire the fields; Y details 443 to 444 names today's fields only to say they are never
read.

## Each ruling, held or not

| Ruling | Verdict | Where |
|---|---|---|
| 1. A printer profile is an Orca printer profile with a nozzle flow, two fields | Held in S 17 to 20, E 37 to 41, C 19 to 21, G 23 to 25, E details 118. Not held in the top document 158 to 162 (finding S14) | |
| 2. A group's filament names a catalog filament, a group's filament profile's parent is one | Held: E 42 to 45 and 114 to 118, C 22 to 25, G 36 to 38 and 193 to 203. The field for the parent is named two ways (M1) | |
| 3. Printer profiles come from the printers, only those for download are listed | Held: C 76 to 101, E 204 to 206 and 261, S 20 to 21, E details 111 and 119 | |
| 4. S owns the rule for the printer profile a plate starts on | Held: S 55 to 65. E 208 to 212 and 241 and C 100 to 101 link and state none. E's link has no anchor (N1). S's change of printer says nothing of a filament that does not fit (S5) | |
| 5. A profile has a form for every printer profile | Held: C 103 to 131, G 158 to 164, S 91 to 92, E 216 to 220. No file says "is not set up" but G 164, which denies it | |
| 6. The sections Printers, Filaments, Profiles, Uploaded files, History | Held: E 84 to 90, S 159 to 163, C 174 to 218, G 146 to 178. No "Slicer profiles", "Profiles made here" or "Print settings" section in any of the twelve files. E's Filaments screen has no rename for a group's filament profile, which G sends there (S3) | |
| 7. E owns the shape and every save | Shape: not held between E details and G details (M1). One rule when another user saved first: held, E 144 to 163, G 138 to 144. Limit 40: held, E 288, G 227 and 253. The slice service's check: E and G give it different triggers (S4) | |
| 8. S owns one table of a printer's states, O's and C's words unchanged | Not held (M2) | |
| 9. Only a lost entry is refused | Held: C 141 to 156 and 220 to 231, G 165 to 166 and 217 to 220, E 387 to 388. G's lost sentence differs from C's (S6) | |
| 10. One printer connector release, owned by S | Held in S 291 to 308; O 250 to 252 and Y 293 to 296 link to it with an anchor that does not exist (S1). S and Y disagree on whether Sentry changes the printer connector (S2). The top document does not name the release (M4) | |
| 11. What may go to Sentry | Held: Y 233 to 261, S 267, G 236 to 238, O 244 to 246. The planted values lack the access code S asks for (S12) | |
| 12. What rests where | Held: S 259 to 277. S 168 to 169 and the top document 28 to 29 and 108 to 109 still say it without the log bucket (S13) | |
| 13. Changes to printers are in the History | Held: S 208 to 210, E 175 to 177, E details 260 to 264. The example sentences differ (S8) | |
| 14. One Sentry error for a model not yet seen | Held in Y 94 to 98 and O 210 to 213. The name differs between O details and Y details (M3), and a slicing-only model sends none (S7) | |

**Y's reviser wrote that the printer connector does not change for Sentry's work. Does that
agree with S and O?** With O, yes: O links to S's release and says nothing of Sentry. With
S, no, in words only. S 293 to 295 says S, O and Y "all change the printer connector", S 378
to 381 speaks of Sentry's "printer connector changes", and S details 327 to 330 lists
"Sentry's connector lines through the relay" under the release's one ability. Y 291 to 296
and Y details 435 to 445 and 503 to 509 say the printer connector already sends each error's
class and frames, that nothing in it changes for Sentry, and that the one thing Sentry needs
from it, the printer's id on its reports, is S's change in S's release. Y's account is the
more exact one and both agree on one release owned by S. The change is finding S2.

## Must fix before the owner reads the set

### M1. G details writes three names E's shape does not have

E owns the shape (ruling 7). E details 73 to 75 and 112 to 114 name the list
`group_filament_profiles`, an entry's parent `catalog_filament`, and a profile's reference
`filament_profile`. G details names the list `group_profiles.filaments` (52), the parent
`parent` (54, 107, 263, 272, 283) and the reference `group_filament_profile` (99, 207, 267,
272, 284, 330). Two builders would write two documents.

Change G details only:

- Line 52: replace `` (`group_profiles.filaments` in its format 2) `` with
  `` (`group_filament_profiles` in its format 2) ``.
- Line 54: replace the row with
  `` | parent | `catalog_filament` of a group's filament profile, a catalog filament's `alias` | ``.
- Line 107: replace `` `parent` = the current filament's alias `` with
  `` `catalog_filament` = the current filament's alias ``.
- Line 263: replace `` | `parent` | string | yes | A catalog filament's alias | `` with
  `` | `catalog_filament` | string | yes | The parent: a catalog filament's alias | ``.
- Lines 272 to 273: replace "a `group_filament_profile` naming no entry, or an entry whose
  `parent` differs from its filament's alias" with "a `filament_profile` naming no entry, or
  an entry whose `catalog_filament` differs from its filament's (the editing design's rule
  10)".
- Line 283: replace "a group's filament profile's `parent` or `settings`" with "a group's
  filament profile's `catalog_filament` or `settings`".
- Lines 99, 207, 267, 284 and 330: replace `group_filament_profile` with `filament_profile`.
  Leave line 319 as it is: there `group_filament_profile` is E's history line kind, which E
  details 270 names so.

### M2. S's table of a printer's states contradicts O and C

Ruling 8 has O's and C's words appear in S's table unchanged. They do not:

- **Model not known.** S 86 makes it "For download", row "Garage printer · Download only".
  O 118 and O 235 to 236 say it cannot be chosen, with the state word "Model not known" and
  another sentence. O is right: with no model the printer selects no printer profile, so
  there is nothing to slice for.
- **Cannot be sent to.** S 88 reads "Download only" and "You can download the sliced file
  and print it another way." O 116 reads "Send not available" and "Download the sliced file
  and print it another way." S has no row for O's P2S (O 117) or for a believed model under
  option 2 of O's choice (O 115).
- **Model outside the profile catalog.** S 87 reads "Cannot slice for it" and "Shop H2C is
  a Bambu Lab H2C. PenguinSlicer cannot slice for this model or send to it yet." C 241 reads
  "Cannot be sliced for" and "PenguinSlicer cannot slice for a Bambu Lab H2C." S has no row
  for C's nozzle outside the profile catalog (C 242) or printer profile not offered (C 243).
- **Nozzle not known.** S 85 says "the printer connector", C 244 "its printer connector".
- **The field names.** S details 45 to 51 proposes `model_state` and `send_standing`; O
  details 88, which owns the field, defines one field, `model_standing`, with the values
  `seen`, `believed`, `slicing_only`, `not_in_catalog` and `model_not_known`.

Change S, S details and one row label of O:

- S 85 to 88: replace the four rows with these four (the file keeps its line count):

  ```
  | Nozzle not known | No, greyed | "Alex's X1C · Nozzle not known" | "PenguinSlicer reads this printer's nozzle when its printer connector reaches it." |
  | Model not known | No, greyed | "Garage printer · Model not known" | "Garage printer has not told PenguinSlicer which Bambu Lab model it is. PenguinSlicer asks again each time the printer connector reaches it." |
  | Cannot be sliced for: a model or nozzle outside the profile catalog, or a printer profile not offered | No, greyed | "Shop H2C · Cannot be sliced for" | The catalog design's line for the case: "PenguinSlicer cannot slice for a Bambu Lab H2C." |
  | Cannot be sent to: two nozzles, a P2S, or a model not yet seen under option 2 of the other-models design's choice | For download | "Shop H2D · Send not available" | The other-models design's line for the case: "PenguinSlicer can slice for a Bambu Lab H2D but cannot send to it yet, because the H2D has two nozzles. Download the sliced file and print it another way." |
  ```

- S details 45 to 51: replace the bullet "**States** map from the printer object ..." with:

  ```
  - **States** map from the printer object, first match wins: `model_standing`
    `model_not_known` (greyed, "Model not known"); `model_standing` `not_in_catalog`, or the
    catalog's selection giving no offered printer profile for `model` and `nozzle` (greyed,
    "Cannot be sliced for"); `nozzle` `null` (greyed, "Nozzle not known"); `model_standing`
    `slicing_only`, or `believed` under option 2 of that design's choice (for download, "Send
    not available"); `state` `offline` or `unreachable` (Not connected); a `current` print
    (Printing); `free`. `model_standing` is
    [other Bambu Lab models](2026-12-15-other-bambu-models-design-details.md)' field, which
    owns its values; the words are its and the catalog's, copied into the page's text table,
    never rebuilt. A `model_standing` of `believed` adds that design's grey line and changes
    nothing else here.
  ```

- S details 546: replace "`model` is `null` and the printer is Download only" with "`model`
  is `null`, and the printer reads Model not known and cannot be chosen".
- O 114: replace the row label "A believed model (options 1 and 3)" with "A model not yet
  seen: a believed model (options 1 and 3)", and O 115's "A believed model (option 2)" with
  "A model not yet seen: a believed model (option 2)", so that S's row "A model not yet seen"
  (S 89) and O's rows carry one name.

### M3. The Sentry error for a model not yet seen has two names

Y details 125 and 178 to 183: the relay's line is `printer_model_not_yet_seen`, the
fingerprint `[relay, model_not_yet_seen, <model>]`, and the once-for-each-model mark is kept
in Y's record of faults sent (`"once": true`). O details 187 to 194: the line is
`model_never_seen`, the kind `model-never-seen`, the grouping `[relay, model-never-seen,
model]`, and "no state is kept". O details 191 to 192 says it follows Y's name.

Change O details 187 to 194 only. Replace the bullet with:

```
- **The line and the Sentry error.** The relay writes `printer_model_not_yet_seen` (`group`,
  `connector`, `printer` (the id), `printer_name`, `model`, `family`) at a printer's first
  report while its model's `standing` is `believed` or `slicing_only`, and for a
  `printer_model_unlisted` printer with `model` `unlisted`; at most once for each printer id
  in a front server's life. [Sentry's design](2026-12-15-sentry-design-details.md) sends it
  as its error "model not yet seen", fingerprint `[relay, model_not_yet_seen, <model>]`, and
  keeps the once-for-each-model mark in its record of faults sent, so a restart that writes
  the line again sends nothing. The owner is mailed once a model.
```

(The words "or `slicing_only`" are finding S7; apply them here in the same edit.)

### M4. The top document does not name the one printer connector release

Ruling 10 ends "The top document says so." The top document 113 to 115 says only that the
owner upgrades the one printer connector "when the change ships", and 492 to 493 says each
spec is "written, reviewed and approved alone", which reads as six separate releases.

Change the top document:

- After the sentence ending "on both sides at once." (line 115), add: "Every change these
  designs make to the printer connector, several printers' and other Bambu Lab models',
  ships as one printer connector release with one restart, which
  [the several printers spec](../specs/2026-12-15-several-printers-design.md#the-moment-this-ships-one-printer-connector-release)
  owns; Sentry's design changes nothing in the printer connector."
- Line 493: replace "and each written, reviewed and approved alone." with "and each
  written, reviewed and approved alone; their changes to the printer connector are released
  together, as the several printers spec says."

## Should fix

### S1. Two links to S's release point at an anchor that does not exist

S's heading (S 291) is "The moment this ships: one printer connector release", so its anchor
is `#the-moment-this-ships-one-printer-connector-release`. O 251, Y 295 and Y details 508
link to `#the-moment-this-ships`.

Change: in O 251, Y 295 and Y details 508 replace
`2026-12-15-several-printers-design.md#the-moment-this-ships` with
`2026-12-15-several-printers-design.md#the-moment-this-ships-one-printer-connector-release`.

### S2. S says Sentry changes the printer connector, Y says it does not

As described under ruling 10 above. Change S and S details to Y's account:

- S 293 to 295: replace "This design, [other Bambu Lab models](...) and [Sentry](...) all
  change the printer connector. Their changes ship as one release with one restart,
  described here, with no old and new together; the other two link to this section." with
  "This design and [other Bambu Lab models](2026-12-15-other-bambu-models-design.md) change
  the printer connector; [Sentry](2026-12-15-sentry-design.md) changes nothing in it and
  reads the printer's id this design adds to its reports. The changes ship as one release
  with one restart, described here, with no old and new together; the other two link to this
  section."
- S 378 to 381: replace "their words for the rows above (models), their printer connector
  changes in this design's one release, and (Sentry) no request body" with "(other Bambu Lab
  models) its words for the rows above and its printer connector changes in this design's one
  release; (Sentry) no request body".
- S details 329 to 330: replace "and [Sentry](2026-12-15-sentry-design-details.md)'s
  connector lines through the relay. A connector without it gets none of the three." with
  "and the printer's id on the connector's reports, which
  [Sentry](2026-12-15-sentry-design-details.md)'s routing reads (Sentry's design changes
  nothing in the connector). A connector without it gets none of these."

### S3. Nobody draws the rename of a group's filament profile

G 157 and 253 say a group's filament profile "is listed and renamed in the Filaments
section". E 109 to 112 lists them on a filament's row and gives the filament's screen Name,
Colour and Place only.

Change E 111 to 112: replace "and its profiles' names with **Change its profiles in
Profiles**." with "its profiles' names with **Change its profiles in Profiles**, and each
group's filament profile those profiles use with **Rename**, which changes only the name
shown." To keep E at 400 lines, join E 9 ("approval.") onto the end of E 8.

### S4. The slice service's check at a save has two triggers

E 140 to 142 and E details 149 to 154: every save of a document that **holds** a group's
filament profile is checked, and refused while the slice service cannot be reached. So a
group with one group's filament profile could not rename a filament during an outage of the
slice service. G 195 to 203 and G details 282 to 290: only a save that **adds or changes** a
group's filament profile, a profile's replaced settings or its chosen process profiles is
checked; "A rename or a removal needs no check." Ruling 7 says "holds"; G's narrower trigger
is the one that harms no unrelated save and still checks every value before it is written,
and G owns the check.

Change E to G's trigger:

- E 140 to 142: replace "**A save that holds a group's filament profile** is first checked
  by the slice service, the only part that knows Orca's settings. While the slice service
  cannot be reached, such a save is refused" with "**A save that adds or changes a group's
  filament profile, a profile's replaced settings or its chosen print settings** is first
  checked by the slice service, the only part that knows Orca's settings. While the slice
  service cannot be reached, such a save is refused".
- E details 149 to 150: replace "A `PUT` whose document holds a group's filament profile is
  sent first" with "A `PUT` that adds or changes a group's filament profile's
  `catalog_filament` or settings, or a profile's `filament_profile`, `overrides` or
  `processes`, is sent first".

### S5. Changing printer at the Send step: a filament that does not fit the other printer

S 100 to 120 covers instances that do not fit and settings the other printer profile does
not allow. It says nothing of the plate's filament having no filament profile for the other
printer profile. This is FRC Team 6238's own case: G-Flex PETG fits only the H2S (E 215), so
a plate in G-Flex PETG changed to an X1 Carbon at someone's home has no rule in S. C 170 to
172 would move it to the first filament that fits, which changes the material without the
user asking.

Change:

- S 108 to 111: after "opening the Settings step." add "A filament with no profile for the
  other printer is named the same way ("G-Flex PETG is not for Alex's X1C."), with **Change
  settings**; the page never changes the filament for the user." If S passes 400 lines,
  delete the sentence "The editing and catalog designs link to this rule and state none of
  their own." at S 64 to 65, which S 372 to 377 says again.
- C 170 to 172: after "gives for a plate whose filament was removed." add "A change of
  printer on the Send step is the exception: there several printers names the filament and
  changes nothing."

### S6. G's sentence for a lost process profile is not C's

C 227: "PenguinSlicer can no longer slice with the print settings 0.24mm Balanced Quality.
Choose others for Structural." G 166: "PenguinSlicer can no longer slice with these print
settings." Ruling 9: G follows C.

Change G 165 to 166: replace "one the catalog lost reads "PenguinSlicer can no longer slice
with these print settings."" with "one the catalog lost reads as the wider catalog design
gives it: "PenguinSlicer can no longer slice with the print settings 0.24mm Balanced
Quality. Choose others for Structural."".

### S7. A slicing-only model's first report mails nobody

O 74 to 77 says a P2S's messages reach the log bucket and "a calibration run that reads
them fills its row". O 210 to 213 and O details 187 to 190 write the line, and so the Sentry
error, only for a believed model or one no table lists. So the owner is not told that a P2S
has appeared, which is exactly a calibration run waiting (ruling 14).

Change O 210 to 211: replace "At the first report of a printer of a believed model, or of a
model no table lists," with "At the first report of a printer whose model is not yet seen (a
believed model, a slicing-only model, or a model no table lists),". O details: as in M3. To
keep O at 400 lines, join O 10 ("approval.") onto the end of O 9.

### S8. The history's sentence for a printer is written two ways

E 167 to 177: an entry is a muted line with the user's name and the time, then "Added the
printer Garage X1C to the printer connector Shop." S 209: "Alex Chen added the printer
Garage H2S to "Shop"."

Change S 209: replace `("Alex Chen added the printer Garage H2S to "Shop".")` with
`("Added the printer Garage H2S to the printer connector Shop.", under the user's name)`.

### S9. A new filament's colour

E 116: each ticked catalog filament becomes a filament "with the colour Orca gives it". C
209 and C details 266 to 267: it "starts grey (Orca gives its filaments no colour)".

Change E 116: replace "with the colour Orca gives it and one configuration profile" with
"in grey (Orca gives its filaments no colour) and with one configuration profile".

### S10. S's confirmations do not use the configuration area's pair of buttons

E 99 to 100: every confirmation in the area, on every design's screens, has the action's
button and "Cancel". S 202 to 203: "with **Remove** and **Keep**".

Change S 203: replace "with **Remove** and **Keep**." with "with **Remove** and **Cancel**."

### S11. An older page and a group's filament profile

G 244 to 246 and G details 329 to 333 need "the older document shape" E serves to leave out
every profile on a group's filament profile. E serves no such view: E 302 to 312 and E
details 173 to 175 serve a page of before today's stored document, which is never written
again and so never holds such a profile. The page that does need the rule is one built for
E's new shape and loaded before G's work is deployed: it reads the profile and would slice
its parent. E's shape holds the field from the start, so the rule belongs to E's page.

Change:

- E details, after line 125 ("the shape holds either answer."), add: "A page that cannot
  send a group's filament profile's settings (every page built before the group profiles
  design) leaves a profile that names one out of the Profile menu, and moves a plate on it
  with today's notice for a profile that went, so it never slices the parent in its place."
- G 244 to 246: replace "and the older document shape it reads leaves out every profile on
  a group's filament profile, so its plate changes profile with the notice it gives: an older
  page never prints a group's filament profile as its parent." with "and, by the editing
  design's rule, leaves every profile on a group's filament profile out of its Profile menu,
  so its plate changes profile with the notice it gives: an older page never prints a group's
  filament profile as its parent."
- G 381 to 382: replace "the older shape served to older pages leaving out profiles on a
  group's filament profile" with "its page leaving out a profile on a group's filament
  profile until the page can send that profile's settings".
- G details 329 to 331: replace "An older page reads the editing design's format 1 view.
  Needed from that design: the view leaves out every profile whose `group_filament_profile`
  is set (and a filament left with no profile, as it already does)," with "An older page
  reads the editing design's format 2 without this design's fields. Needed from that design:
  its page leaves out every profile whose `filament_profile` is set,".

### S12. G says a rollback shows the built-in default; E forbids it

G 246 to 247: "A rollback past the editing design's new shape shows the built-in default
until the newer front server returns." E 296 to 308: at no moment does a front server show
a group the built-in default because of a document's form, and after a release is put back
every group sees the configuration it had before this work.

Change G 246 to 247: replace that sentence with "A rollback past the editing design's new
shape shows each group the configuration it had before that work, as the editing design
says, until the newer front server returns."

### S13. "The server does not keep" and "nowhere on the server", without the log bucket

Ruling 12: S says where a serial number and an address rest and does not write "nowhere on
the server" without the log bucket. S 168 to 169 says "No serial number or IP address, which
the server does not keep". The top document 28 to 29 and 108 to 109 say "nowhere on the
server".

Change:

- S 168 to 169: replace "No serial number or IP address, which the server does not keep;
  both are on the printer's and its printer connector's screens." with "No serial number or
  IP address: the state bucket and the relay's records hold neither, and both are on the
  printer's and its printer connector's screens."
- Top document 28 to 29: replace "which rest on its printer connector and nowhere on the
  server." with "which rest on its printer connector; on the server only the printer
  messages kept in R2 for calibration runs still hold a serial number and an address."
- Top document 108 to 109: replace "and rest there, nowhere on the server." with "and rest
  there; the server keeps none of them but in the printer messages kept in R2 for
  calibration runs."

### S14. The top document against the revised specs

- **"Printer profile" for Orca's own.** Top document 158 and 160 say "the four H2S printer
  profiles" and "48 printer profiles", which under ruling 1 are Orca printer profiles (C 40
  and 46 count 78 printer profiles). Change: line 158 "the four H2S printer profiles" to
  "the four H2S Orca printer profiles"; line 160 "48 printer profiles (12 models, four
  nozzles each)" to "48 Orca printer profiles (12 models, four nozzles each), which make 78
  printer profiles once each has its nozzle flow".
- **Every profile available without condition.** Top document 44 to 46 and 151 to 152. C
  143 to 156 leaves out what the offered list names, C 147 to 150 puts a printer profile
  whose one-off slice fails on that list, and C's choice may hide a filament with no High
  Flow form. Change line 45: replace "becomes available, standard and High Flow;" with
  "becomes available, standard and High Flow, but for the entries the offered list names;".
  Change line 152: after "(the owner, Tue 2026-12-15)" add ", but for the entries the
  offered list names, each with its reason".
- **Sending where the model has Developer Mode.** Top document 37 to 38 and 227 to 229. O
  71 to 77 keeps the P2S and the two-nozzle models to slicing only whatever their Developer
  Mode. Change line 38: replace "and for sending where the model has Developer Mode." with
  "and for sending where the model has Developer Mode and its reports are understood: the
  spec keeps the P2S and the two-nozzle models to slicing only for now."
- **One Sentry project or two, and the address.** Top document 295 to 298 says two Sentry
  projects and the address as "a plain setting in the repository". Y 34 to 37 and 343 to 375
  recommends one project and puts it to the owner; Y 314 to 316 and 328 to 329 keeps the
  address out of the repository. Y 397 to 398 already lists the difference. Change line 298:
  after "configure and read Sentry." add "The spec puts one project against two to the owner
  and recommends one, with the address kept out of the repository."

### S15. "What the owner must do" leaves out the choices in S, O and Y

E 362, C 325 and G 373 name their choices there. S 324 to 326 names none of its two; O 288
says "Nothing." above three choices; Y 339 says "Nothing to set up" above one.

Change:

- S 324: put "Decide the two choices below. " before "Start the shop's printer connector
  again".
- O 288: replace "Nothing. For a calibration run sooner," with "Decide the three choices
  below. For a calibration run sooner,".
- Y 339: replace "Nothing to set up:" with "Decide the choice below. Nothing to set up:".

### S16. The order of a profile's chosen process profiles

C 109 to 110 fills a missing choice from the choices of the same configuration profile,
"the earliest choice first", and C 303 and C details 26 and 406 ask E to keep them "in the
order chosen". E details 115 says only "0 to 20, at most one for each printer profile".

Change E details 115: after "at most one for each printer profile;" add "kept in the order
the user chose them, which the wider profile catalog's rule reads;".

### S17. The planted values lack an access code

S 380 to 381 asks Sentry for a test "with a planted access code" on the routes that add or
change a printer. Y 256 to 261 and Y details 447 to 448 plant a part name and a serial
number only.

Change Y details 448: replace "Planted: `PLANTED-PART-7f3a` and `0938PLANTEDSN0001`." with
"Planted: `PLANTED-PART-7f3a` and `0938PLANTEDSN0001`, and in the bodies of the routes that
add or change a printer the access code `PLANTEDCODE01`."

### S18. One page line of C's has no row in Y's table

Y 47 to 48: every line has a row in the details' table, and a test fails on a line with
none. C details 253 to 259 adds three page lines: `catalog_lost_shown`,
`printer_profile_none` and `process_fallback_shown`. Y details 112 lists the first two.

Change Y details 112: after `` `printer_profile_none` `` add ``, `process_fallback_shown` ``.

### S19. "Not in the catalog" and "outside the profile catalog"

O 22 to 23 and 62 name the standing "not in the catalog"; C 241, S 87 and ruling 8 say
"outside the profile catalog". O 120 already says "A model outside the profile catalog".

Change O 22 to 23: replace "**not in the catalog**" with "**outside the profile catalog**";
O 62: replace "are **not in the catalog** until" with "are **outside the profile catalog**
until". O details 88 keeps the stored value `not_in_catalog`; add after it in O details 88
"(`not_in_catalog` is the standing the design calls outside the profile catalog)".

### S20. Code-level names in Y's spec file

Y 75 and 396 name `robots.txt`; Y 314 gives the Sentry project's name `penguinslicer`; Y 195
gives an error code in a title. The other five spec files hold none.

Change: Y 75, replace "a favicon and a `robots.txt`" with "a favicon and the file that
tells crawlers to stay away"; Y 396, replace "No favicon or `robots.txt` is served." with
"No favicon and no file for crawlers is served."; Y 314, replace "**PenguinSlicer's Sentry
project,** `penguinslicer`, in the owner's organisation" with "**PenguinSlicer's Sentry
project,** in the owner's organisation". Leave Y 195: a mail's title is what the owner
reads, and the code is part of it.

### S21. A sentence a user reads says "team"

G 78 to 79 quotes the service's two sentences, the second "Tell the PenguinSlicer team what
you were doing when it happened." It is the sentence the product has today (the error
report's contract, line 55), and changing it is outside these specs (the top document 441
to 442 and 536 to 537), but the spec need not repeat it.

Change G 77 to 79: replace "the tab shows the service's two sentences ("Something went
wrong inside PenguinSlicer." and "Tell the PenguinSlicer team what you were doing when it
happened.") and cannot be changed." with "the tab shows the service's two sentences for a
failure of the service and cannot be changed."

## Notes

- **N1.** E 211 links to S with no anchor. Change `(2026-12-15-several-printers-design.md)`
  there to `(2026-12-15-several-printers-design.md#which-printer-a-plate-starts-on)`.
- **N2.** G 134 is two lines joined (133 characters) to hold the file at 400. Rewrap G 133
  to 136 as one paragraph at the file's width; it still takes four lines.
- **N3.** S 60 says "the first printer profile enabled for download" without saying first by
  what. Change to "the first printer profile enabled for download, in the order the Printers
  section lists them".
- **N4.** "Print settings" is on screen both a process profile (C 26 to 27, E 46, G 158) and
  the tab of single settings in advanced settings (G 42, 68). The two are a set and its
  members, and the specs use "a print setting" for one. No change; a question for the round
  of HTML mockups.
- **N5.** G 72 to 73 shows "Filament profile: Generic PETG" where Generic PETG is a catalog
  filament, not a filament profile in C's sense. No change; the same round.
- **N6.** C details 26, 265 and 442 say "the editing spec" where every other file says "the
  editing design". Change the three to "the editing design".
- **N7.** C 287 gives the stored words `"standard"` and `"high_flow"` in the spec file.
  Change "("standard" or "high_flow", the sliced file's words)" to "(standard or High Flow,
  in the sliced file's words)".
- **N8.** Today's state outside "Differences from the code as built". Each spec opens with
  "The problem", which states today, and each owner's choice has its "Today" paragraph,
  which the owner's rule for a choice asks for. Outside those, today is narrated in E 54 to
  59 and 66 to 68 (what the reload glyph did, which the rulings asked E to say), E 234, E
  247, C 3 to 4, C 263 to 268 (the table's "Today" column), O 159 and S 143. No change
  proposed: none is a history of how the design came about.
- **N9.** The top document 249 says "a model never seen" and 173 says every user "enables
  or disables entries for the group from that list", where C makes filaments added, printer
  profiles selected by printers, and process profiles following the printer under its
  recommendation. Change line 249 "a model never seen" to "a model not yet seen". Leave 173
  until the owner has answered C's choice on process profiles.

## One name per thing

Every concept still named two ways, and every word used for two things, with the finding
that removes it:

| What | The names or uses | Where | Finding |
|---|---|---|---|
| The list of a group's filament profiles, its parent field, a profile's reference to one | Three pairs of names | E details 73 to 75, 112 to 114; G details 52, 54, 99, 107, 207, 263, 267, 272, 283, 284, 330 | M1 |
| A printer that can be sliced for and not sent to | "Download only", "Send not available" | S 86, 88; O 115 to 117 | M2 |
| A printer whose model cannot be sliced for | "Cannot slice for it", "Cannot be sliced for" | S 87; C 241 to 243 | M2 |
| The printer object's field for a model's standing | `model_state` with `send_standing`, `model_standing` | S details 45 to 49; O details 88 | M2 |
| A model PenguinSlicer has not printed on | "a believed model", "a model not yet seen", "model never seen" | O 24, 114; S 89, Y 94; O details 187, top document 249 | M2, M3, S7, N9 |
| The Sentry error for it | `model_never_seen` and `model-never-seen`, `printer_model_not_yet_seen` and `model_not_yet_seen` | O details 187 to 193; Y details 125, 178 to 179 | M3 |
| A model the profile catalog lacks | "not in the catalog", "outside the profile catalog" | O 22 to 23, 62; C 241, S 87 | S19 |
| "Printer profile" | Used for an Orca printer profile | Top document 158, 160 | S14 |
| The second button of a confirmation | "Keep", "Cancel" | S 203; E 99 to 100 | S10 |
| The other design | "the editing spec", "the editing design" | C details 26, 265, 442 | N6 |
| "Print settings" | A process profile, and the single settings of advanced settings | C 26 to 27, E 46, G 42, 68, 158 | N4 |
| "Filament profile" on screen | Names a catalog filament | G 72 to 73 | N5 |

Checked and found with one name across the set: printer connector, printer, printer
profile for download, printer choice, plate's target, nozzle flow, catalog filament,
filament, configuration profile, group's filament profile, own filament profile, offered
list, "No longer offered" and lost, configuration area, the five sections, configuration's
history, delivery job, last ending, print stop, calibration run.

## Each spec as a document for its reader

| Spec | Lines | Code-level names | "student", "mentor", "team" in a user's sentence | Links to other specs |
|---|---|---|---|---|
| S | 399 | None | None | All real links to files that exist |
| E | 400 | None | None | All real links; one lacks an anchor (N1) |
| C | 399 | Two stored words (N7) | None | All real links |
| G | 400, one line joined (N2) | None | One, quoted from the product (S21) | All real links |
| O | 400 | None | None | All real links; one anchor does not exist (S1) |
| Y | 400 | Three (S20) | None | All real links; one anchor does not exist (S1) |

The listing of `docs/specs/` holds all twelve files the links name, and
`2026-12-13-g-flex-petg-filament-design.md` (G 35). The links out of the folder (the plan,
the top document, the owner's feedback, the two Sentry briefs, the research note, the
wizard's guide and its heading "A printer that cannot be connected to") all point at files
and headings that exist. "FRC Team 6238" appears only as the group's own name in prose (S
36, O 32, Y 26), which the terms allow.

## The owner's choices across the set

Twelve choices, each in its own section with what it is, today, the options, a
recommendation and what is not known.

| Spec | The choice | The recommendation |
|---|---|---|
| S 328 to 348 | Where the plate's printer is chosen: only at the Send step, or also on the Layout step's line of figures | Also on the Layout step's line |
| S 350 to 368 | Who may send to a printer at someone's home | No limit; the place is named at the press |
| E 364 to 388 | Put back in the History | Put back, on each of the newest 20 saves |
| C 330 to 352 | Whether process profiles are enabled one by one | They follow the printer |
| C 354 to 386 | A filament with no High Flow form on a High Flow nozzle: hidden, or offered with the standard values | Offered with the standard values, once the one-off slice shows Orca using them; hidden if it does not |
| G 285 to 308 | How a group's filament profile is named and kept | Named by the page, removed with the last profile that uses it |
| G 310 to 341 | One value, or one for each nozzle flow | One for each nozzle flow |
| G 343 to 369 | A temperature far past what a printer takes | A refusal past a fixed ceiling, with the note |
| O 290 to 311 | Two-nozzle models | Slicing only |
| O 313 to 343 | Sending to a believed model | Send, with the first-prints paragraph |
| O 345 to 370 | Fault sentences for the X1, P1 and A1 | The code alone now, and a reading of the terms before taking tables from Bambu Lab's server |
| Y 343 to 375 | One Sentry project or two | One, the front server the only sender |

Choices that depend on each other:

- **C's High Flow choice and G's value for each nozzle flow.** Under C's "offered with the
  standard values", a High Flow printer prints a filament whose filament profile lists one
  variant. G 333 and G details 72 to 73 then keep one value for it, so a value a user saved
  "for the High Flow nozzle" elsewhere is not what such a filament prints. The two answers
  should be read together.
- **C's process profiles one by one and E's shape and G's Profiles screen.** Option B adds a
  list to the configuration that E's shape (E details 106 to 116) does not hold and E's
  limits (E 285 to 292) do not bound, and shortens the menu G 158 to 161 draws.
- **G's naming choice and E's Filaments section and Put back.** "Named and kept by the user"
  moves removal into E's Filaments section (E 120 to 124 would name the profiles using it)
  and adds a menu to G's Profiles row; either way E's Put back restores or removes group's
  filament profiles others saved (E 370 to 372).
- **O's sending to a believed model and S's table and E's History.** Option 2 turns every
  believed model into a "Send not available" row of S's table (M2's fourth row); option 3
  adds a History entry and a stored answer for each printer (O 333 to 338, E 175 to 177).
- **O's two-nozzle choice and C's offered list.** Slicing only holds only where C offers a
  printer profile for the model (O 303 to 305, C 147 to 150); "send to the right nozzle"
  rests on C's rule for the main nozzle (C 87 to 90).
- **S's where the printer is chosen and the owner's direction on the main screen.** Option
  2 puts a control on a main-screen line; the owner's feedback says "Sending a print is
  where a user says which printer" and asks for least weight on the main screen. S 335 to
  346 says so.
- **Y's one project or two and the top document.** The top document 295 to 298 states two
  projects as the pattern taken over (S14).

## The three stories, end to end

### Story 1: a new group with a P1S signs in, sets up, pairs, adds its printer, slices and sends

It reaches a print, on beliefs the specs state.

1. Signing in gives the built-in default (E 184 to 188). Whether a person outside the
   owner's Onshape account can approve the app is outside the six specs (the top document
   370 to 372).
2. The gear, Printers, Add a printer connector, Pair, Add a printer with the three values,
   Developer Mode's cost stated above the fields (E 195 to 204, S 171 to 197, O 91 to 105).
   The printer is added only once its printer connector has connected to it.
3. Its model and nozzle select a printer profile (C 76 to 94). Whether a P1S reports its
   nozzle flow is not known; it is then sliced as standard and its line in Printers says so
   (C 84 to 86, 317 to 319).
4. The plate starts on it by S's rule (S 57 to 61). Generic PETG and Generic PLA fit;
   G-Flex PETG reads "Not for this printer" (E 213 to 215, C 165 to 167). Each profile falls
   back to 0.20mm Standard with C's grey line (C 117 to 131).
5. Send: a P1S is a believed model; under O's recommended option it can be sent to, with
   the first-prints line (S 89, O 131 to 140), a refusal when it has no storage card (O
   149), a whole fresh report before the start, which may wait up to a believed 300 seconds
   (O 176 to 189, 279 to 280), and one Sentry error to the owner (Y 94 to 98).

Where it still catches: the Sentry error's name (M3); S's table would show a printer whose
model is not yet known as "Download only" where O refuses it (M2). Neither stops the story
as written for a P1S that answers the model question.

### Story 2: FRC Team 6238 with a printer connector at the shop and one at a house, changing printer at the Send step

It reaches a print.

1. Two named printer connectors, each with its printers, added from the page (S 43 to 47,
   159 to 206). The upgrade turns today's pairing into one printer connector and one printer
   (S 291 to 308).
2. The plate starts on the printer the user last sent to (S 58). At Send the shop's printer
   reads Printing; the blue line offers a free printer that takes the plate as it is (S 94 to
   98), or the menu is used.
3. Same printer profile: the same sliced plate is sent. Another printer profile: sliced
   again with the same parts, layout, profile and settings, or laid out again when instances
   do not fit, with a way back (S 100 to 120). The house's printer connector offline reads
   Not connected, nothing queues (S 122 to 128).
4. The plate-clear line names the place (S 136 to 138).

Where it still catches: a plate in a filament the other printer has no filament profile
for, G-Flex PETG above all, has no rule at the change (S5). The confirmation buttons and the
history sentence differ from E's (S10, S8).

### Story 3: a user saves a cooler-fan PETG as the group's profile, and another user slices with it for a different printer

It reaches a print in the spec files; a builder following the two details files would not
get there until M1 is applied.

1. The first user changes the fan on the Filament tab and presses Save as profile; the
   change becomes the group's filament profile "PETG Low fan" on the catalog filament
   Generic PETG, checked by the slice service inside E's save (G 109 to 136, 193 to 203).
2. The second user's page reads the configuration again when the Profile menu opens (E 66
   to 68) and offers Low fan. Its filament fits wherever Generic PETG fits (C 139). Its
   process profile on the other printer profile is filled by C's rule, shown as "Automatic"
   in Profiles (C 103 to 115, G 158 to 164).
3. The page sends the parent's filament profile for that printer profile with the replaced
   settings; the slice service builds it for the slice job (G 180 to 191). The fan value
   prints as typed on every printer profile (G 189 to 191).
4. Send treats it as its parent (G 205 to 211).

Where it still catches: the three field names (M1). Under G's recommended "one for each
nozzle flow", a setting Orca keeps for each flow (G 315 to 316 names the nozzle temperature,
flow ratio, flow limit and retraction among the 36; neither G file says whether a fan
setting is one) saved on a High Flow printer prints the parent's value on a standard one
with nothing on the main screen saying so; G 330 to 336 puts that to the owner. If a fan
setting is among the 36, this story's second user gets the parent's fan on the other nozzle
flow: G's choice section should name the fan settings' case when the list is read. A page
loaded before G's
work is deployed has no stated rule yet (S11).
