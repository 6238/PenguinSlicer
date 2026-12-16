# Editing an Onshape group's configuration: details for the builders

Not needed for approval. Sectioned like
[the design](2026-12-15-editing-a-groups-configuration-design.md); read it first. Names
marked *proposed* are the builder's to settle; every shape that passes between components is
fixed here and goes into its contract under "To be built" before it is built.

## The code today, verified Wed 2026-12-16

- `front/src/penguin_front/configuration.py`: `GET` and `PUT /api/configuration`; the six
  rules in `parse`; `MAX_CONFIGURATION_BYTES = 262_144`; `MAX_FILAMENTS = MAX_PROFILES = 20`;
  `MAX_NAME_CHARS = 40`; the conditional write on `based_on` (`if_marker`, `if_absent`), the
  repeat recognised by equal canonical bytes (`_repeated`), the line `configuration_edited`
  (`group`, `user_key`, `user_name`, `revision`, `changes` as leaf paths with old and new) and
  `configuration_invalid` (`rule`, `path`, `why`, `revision`). Stored at `config/<group>.json`.
  An invalid stored document is served as the default (`_default`). `records.FORMATS
  ["configuration"]` is 1; a document of another format "is not a format this server reads".
- The revision is the store's marker: the SHA-256 of the contents in the folder form
  (`buckets.py`), the ETag (MD5 of a single-part object) in R2 (`front/README-details.md`).
  Equal contents give equal revisions.
- `front/src/penguin_front/default_configuration.json`: one printer, `Bambu Lab H2S 0.6
  nozzle`; each filament's profiles name one filament profile.
- `wizard/src/opening.js`: `GET /api/configuration` at opening and from the reload glyph
  (`#config-refresh`, `panel.onReloadConfiguration`, lines 89-97: the configuration, then the
  table of settings when it lacks the configuration's printer); `wizard/src/index.html:29`
  draws it as `↻`, titled "Reload the configuration", at `opacity: 0.35`
  (`wizard/src/css/panel.css:70`). `settleChoice` in `wizard/src/configuration.js` keeps the
  choice by name; the sentences `CONFIG_FILAMENT_GONE`, `CONFIG_PROFILE_GONE`,
  `CONFIG_NOW_USES` in `wizard/src/sentences.js`. No `PUT` is sent.
- `contracts/wizard-front-server.md`, "The configuration" and "A page loaded before a deploy"
  (a raised format is served only to a page whose `X-PenguinSlicer-Page` names a version that
  reads it).
- `front/README-details.md`, "Two front servers at once": both front servers work on one set
  of buckets for up to about 48 seconds at a deploy.

## The configuration button and the area

- The gear replaces `#config-refresh` in the header's configuration line (*proposed* id
  `#config-open`), an icon button with the panel's own tooltip "Configuration" and the
  accessible name "Configuration of <name>". Hidden inside advanced settings and the area.
  Its weight is settled in the mockup round.
- The area is a view over the panel like advanced settings (`wizard/README.md`, "Advanced
  settings"): what it covers cannot be reached by keyboard; opening puts focus on the title;
  closing returns focus to the gear. Its state (open, which section, the Onshape group it was opened
  for) lives in the page's memory only, never the browser's storage.
- A change of current Onshape group (the Onshape group of the Onshape document, phase 4) while the area is open
  closes it, after the leave confirmation when a section screen holds an unsaved change. A
  save carries the Onshape group the area was opened for, never the current one.
- The new-version reload (`wizard/README.md`, "The page reloading itself for a new
  version") also waits while a section screen holds an unsaved change.
- The page reads `GET /api/configuration?shape=new` (*proposed* query) at every step move,
  on closing the area, on `visibilitychange` to visible and when the Filament or Profile menu
  opens (at most once a second, *proposed*), coalesced as `reloadConfiguration` is today.
  When the revision differs from the held one, it then reads the catalog entries the
  [wider profile catalog](2026-12-15-wider-profile-catalog-design-details.md) defines.
- The confirmation's buttons: the action's verb, then "Cancel". The other designs' screens
  in the area use the same pair.

## The configuration document, format 2

To be built in `contracts/configuration.md`, format `2`; examples
`contracts/examples/to-be-built/configuration-default.json` (the built-in default in format
2) and `configuration-hand-written.json` in format 2.

```json
{
  "format": 2,
  "saved": {"save": "q7m2c9xk4h8d1v6tz3pa", "by": {"name": "Alex Chen"}, "at": "2026-12-15T23:32:04Z"},
  "upload_units": "mm",
  "download_printers": [
    {"printer": "Bambu Lab X1 Carbon 0.4 nozzle", "nozzle_flow": "standard"}
  ],
  "group_filament_profiles": [
    {"id": "g4n8w2re", "name": "PETG Low fan", "catalog_filament": "Generic PETG"}
  ],
  "filaments": [
    {
      "id": "k3v9q2ma",
      "name": "PETG",
      "colour": "#1f6fd1",
      "catalog_filament": "Generic PETG",
      "profiles": [
        {
          "id": "p7d2x81c",
          "name": "Structural",
          "purpose": "bearing blocks, brackets and other parts that carry load",
          "overrides": {"enable_support": "1", "wall_loops": "6"},
          "processes": [
            {"printer": "Bambu Lab H2S 0.6 nozzle", "nozzle_flow": "high_flow",
             "process": "0.24mm Balanced Quality @BBL H2S 0.6 nozzle"}
          ]
        },
        {
          "id": "m2c8r5tw",
          "name": "Low fan",
          "purpose": "PETG layers that must hold together",
          "filament_profile": "g4n8w2re",
          "processes": []
        }
      ]
    }
  ]
}
```

| Field | Rule | Filled by |
|---|---|---|
| `format` | `2` | this design |
| `saved` | Written by the front server at every save, whatever the page sent: `save` (the save's id), `by.name`, `at` (RFC 3339 UTC). Absent from the built-in default and a document placed by hand | this design |
| `upload_units` | `"in"` or `"mm"` | this design |
| `download_printers[]` | 0 to 10 printer profiles enabled for download, each `{printer, nozzle_flow}`, `nozzle_flow` `"standard"` or `"high_flow"`, unique pairs. Empty in the built-in default: an Onshape group with no printer and none for download slices for the built-in default's printer profile (H2S 0.6 nozzle, High Flow) by the [several printers design's rule](2026-12-15-several-printers-design.md) | [wider profile catalog](2026-12-15-wider-profile-catalog-design.md) (screen), this design (home and rules) |
| `group_filament_profiles[]` | 0 to 40; `id`, `name` (unique in the list), `catalog_filament`; every other field is the Onshape group profiles design's | [Onshape group profiles](2026-12-15-group-profiles-design.md) |
| `filaments[]` | 1 to 20; `id`, `name` (1 to 40, unique), `colour` (`#` and six hex), `catalog_filament` (C's alias: 1 to 80 characters, no `" @"`), `profiles`, `note`? | this design |
| `filaments[].profiles[]` | 1 to 20; `id`, `name` (1 to 40, unique in the filament), `purpose` (1 to 120), `overrides`? (process settings, as today's), `filament_profile`? (an Onshape group's filament profile's `id`), `processes`, `note`? | this design (shape), Onshape group profiles (screens and the filament settings) |
| `processes[]` | 0 to 20, at most one for each printer profile; kept in the order the user chose them, which the wider profile catalog's rule reads; `printer`, `nozzle_flow`, `process`. A printer profile with no entry takes the wider profile catalog's rule at slicing, unsaved | this design (shape), Onshape group profiles (screen), wider profile catalog (the rule) |
| `note` | 0 to 2,000 characters, anywhere today's contract allows it | — |

A printer profile is always two fields, `printer` and `nozzle_flow`, never one string. The
document lists no printer profile that a printer selects; those come from the printers.

**`filament_profile` on a profile.** A profile prints with its filament's catalog filament,
or, where it names one, with an Onshape group's filament profile whose `catalog_filament` equals its
filament's. Which profiles name one, and when an Onshape group's filament profile is removed, follow
the Onshape group profiles design and its owner's choice on how one is named and kept; the shape
holds either answer. A page that cannot send an Onshape group's filament profile's settings (every
page built before the Onshape group profiles design) leaves a profile that names one out of the
Profile menu, and moves a plate on it with today's notice for a profile that went, so it
never slices the parent in its place.

**Identifiers.** `id` is 1 to 16 characters of `[a-z0-9]`; a filament's unique among
filaments, a profile's unique within its filament (the stored plate keeps both, so nothing
needs it unique across filaments; no screen moves a profile between filaments), an Onshape group's
filament profile's unique in its list. The wizard makes 8 random characters when it adds one.
Never shown to a user.

**Rules added to "When a document is invalid"** (numbers continue the contract's):

7. an `id` is missing, of the wrong form, or repeated where it must be unique;
8. `download_printers` breaks its form or limit, or repeats a pair;
9. a profile's `processes` breaks its form or limit, or names one printer profile twice;
10. a profile's `filament_profile` names no Onshape group's filament profile, or one whose
    `catalog_filament` differs from its filament's;
11. `group_filament_profiles` or a `catalog_filament` breaks its form or limit;
12. `saved` breaks its form (in a document read from storage; a page's `saved` is replaced).

Rule 5 of format 1 (a profile's `printer` equals the document's) applies to format 1 only.
The front server checks no name against the profile catalog and no override against the
table of settings: those are the slice service's checks, and a lost entry is the wider
profile catalog's case. A `processes` entry for a printer profile the Onshape group no longer slices
for is kept and unused.

**The slice service's check at a save.** A `PUT` that adds or changes an Onshape group's filament
profile, a profile's replaced settings or its chosen process profiles (compared with the
document it replaces) is sent first to the slice service's check of the
[Onshape group profiles design](2026-12-15-group-profiles-design-details.md), for every printer
profile the Onshape group slices for (its printers' and `download_printers`); a refusal is
`422` with that design's code, and the slice service unreachable is today's `503
front.slice_unreachable` (a failure of the service, retryable), with nothing written.

**Format 1 read as format 2** (*proposed* `configuration_formats.upgrade`), in memory only,
never written back to `config/<group>.json`: `download_printers` = `[]` when `printer` is
the built-in default's (`Bambu Lab H2S 0.6 nozzle`), else `[{printer, "high_flow"}]` (every
format 1 document is sliced High Flow); each filament's `catalog_filament` = its profiles'
filament profile's name before `" @"`; each profile's `process` becomes its one `processes`
entry for `{printer, "high_flow"}` and its `overrides` are kept; `group_filament_profiles`
empty; ids derived as the first 8 characters of a base-32 SHA-256 of `"f\n" + name` for a
filament and `"p\n" + profile name` for a profile, stable across reads until the first save
writes them; a collision is broken by appending a digit in document order. A filament whose
profiles name filament profiles of two catalog filaments becomes one filament per catalog
filament, the later ones named "<name> 2", "<name> 3" in document order.

The built-in default ships in both shapes: format 2 for new pages, today's file for pages
of before. One conversion, in the front server only; the wizard never converts.

## Storage, and the move during a deploy

- **Today's document** `config/<group>.json` (format 1) is never written by this release or
  any later one. It is read to start an Onshape group's format 2 document while none exists, and
  served as it is to a page of before.
- **The format 2 document** is at `config-2/<group>.json` (*proposed*), kind `configuration`,
  format 2.
- `GET` with `shape=new`: `config-2/<group>.json` when present (served as default with
  `unusable` when it breaks a rule), else `config/<group>.json` converted (`revision: null`,
  `source: "group"`), else the built-in default (`revision: null`, `source: "default"`).
  `revision` is always the format 2 document's marker or `null`.
- `GET` without it (a page of before): exactly today's behaviour on `config/<group>.json`.
- `PUT`: `based_on: null` writes `config-2/<group>.json` with `if_absent`; otherwise
  `if_marker`.
- **Retiring the read for pages of before:** the first release after the log shows no `GET
  /api/configuration` without `shape=new` for 7 days stops answering it in today's shape.
  `config/<group>.json` stays, read for an Onshape group's start.

**Requirement and its tests.** No front server serves the default, or a document it cannot
slice with, because of a document's format, during the overlap; no order of releases is
relied on. Front server, fast suite: after a first
save, every kind of change, a Put back and a repeat, the bytes of `config/<group>.json` are
unchanged and no other key under `config/` is written; a request without `shape=new` gets
today's document byte for byte; `config-2/` is never read without `shape=new`. Wizard, Node:
an answer in format 1 to a `shape=new` read, or a save answered `422` with rule 2, from an
answer whose `X-PenguinSlicer-Version` is older than the page's own, is a quiet retry.

**Contract amendment.** `contracts/wizard-front-server.md` says a raised format is served
only to a page whose version reads it. This design amends that sentence to "a format the
page asks for": a page states what it reads, and the server keeps no table of versions.

## Reading and saving

To be built in `contracts/wizard-front-server.md`, "The configuration".

**`GET /api/configuration?shape=new`**: `configuration` (format 2), `source`, `name`,
`revision`, and `unusable`: `null`, or `{"why": "<the reason a person writing by hand
understands>"}` when `source` is `"default"` because the stored format 2 document breaks a
rule. Who saved last is the document's own `saved`; no history read is made.

**`PUT /api/configuration`** takes `{configuration (format 2), based_on, save}` and
optionally `put_back` (a save's id, only with Put back). `save` is required: 20 characters of
`[a-z0-9]`, made by the page once for each press of Save and sent unchanged with every try;
any other form is `400 front.bad_request` before any read. The front server writes `saved`
into the document, so every saved document's contents, and so its revision, differ from
every earlier one of the Onshape group. Answers:

- `200 {revision, source, name}` after the conditional write and the history entry.
- **A repeat.** The stored document's `saved.save` equals `save`: answered `200` with its
  revision; the entry is written if missing. An entry `config-history/<group>/<save>.json`
  already exists while the stored document has moved on: answered `200` with the current
  revision and `"repeated": true`; the page then reads the configuration.
- `409 front.configuration_changed` otherwise when `based_on` is stale. The page reads the
  configuration again and composes the message from the newer document's `saved` and from
  comparing the item its screen edits, by `id`, in the two documents. A newer document
  without `saved` (placed by hand) gives the sentence "Another user of <group> saved a change
  to the configuration after you opened this screen."
- `422 front.configuration_invalid` (rules 1 to 12; format 1 refused with rule 2: no page
  writes it), `429 front.too_many_requests` past 20 saves a minute by one user (with
  `Retry-After`), and the slice service's check above.

Every refusal a screen can cause is prevented on the screen: the last filament, the last
profile of a filament, a taken or empty name, each limit. A `422` that still arrives is
shown as a failure of the service with the front server's `detail` under Details.

## The history

**Storage** in the state bucket, kind `configuration_history`, format 1 (`records.FORMATS`),
under `config-history/<group>/` (*proposed*):

- `<entry>.json`, the head: `format`, `entry`, `at`, `user` (`{"id", "name"}`), `kind`
  (`"save"` or `"printers"`), `revision` and `based_on` (saves only), `put_back` (or `null`),
  `lines` (at most 50, then `{"what": "more", "count": n}`), at most 16 kB.
- `<entry>.document.json`: the configuration as saved, for saves only.
- `<entry>.unusable`: the unusable document's bytes, copied unchanged on the save that
  replaced it, at most 256 kB (a larger stored file is not read today and is not copied);
  deleted with its head. Never offered for Put back.

A save's entry id is its `save`. A printer entry's id is made by the front server in the same
form.

- Written after the conditional write succeeds: the document file, then the head.
- After writing, heads beyond the newest 100 (by `at`) are deleted with their files, and
  document files beyond the newest 20 saves. Worst case for an Onshape group: 100 × 16 kB + 20 × 256
  kB + 256 kB, about 7 MB.
- A failure to write the entry after the configuration was written is the line
  `configuration_history_failed` (*proposed*) and does not fail the save; a repeat of the save
  writes it. With no repeat the entry is lost (accepted).

**Printer entries.** The several printers design calls, in the front server's process (the
relay runs there), `configuration_history.record_printers(group, user, entry, lines)`
(*proposed*), with lines `{"what": "printer" | "printer_connector", "how": "added" |
"renamed" | "removed", "name", "old_name"?, "connector_name"?}`, the one shape of
[several printers' details](2026-12-15-several-printers-design-details.md#the-printers-screen).
`entry` is the identifier the relay makes from the record and the change; an entry already
written answers done and writes nothing, so a repeated call writes one entry. Never a serial
number, IP address or access code: the function takes no other field. A printer entry is not
counted in the 20 saves a minute.

**Lines.** The front server compares the old and new documents: filaments, profiles and
Onshape group's filament profiles by `id`, `download_printers` and `processes` by printer profile.
Each line is `{"what", "how", "name", "old_name"?, "filament"?, "printer"?, "nozzle_flow"?,
"position"?, "value"?}` with `what` one of `filament`, `profile`, `profile_process`,
`group_filament_profile`, `download_printer`, `upload_units`, `started_from_default`,
`unusable_replaced`, `put_back`, `section`, `printer`, `printer_connector`, `more`; and `how`
one of `added`, `removed`, `renamed`, `changed`, `moved`. A change no row covers is `section`
`changed` with the section's name. The wizard turns lines into the design's sentences; the
other designs add `what` values and their sentences. The log line `configuration_edited`
carries these lines in place of leaf paths, so a reorder does not write the whole document
into one line.

**`GET /api/configuration/history`**: `{"entries": [ {"entry", "at", "by": {"name"}, "kind",
"put_back", "has_document", "lines"} ]}`, newest first, every kept entry; reads heads only.
Signed in, Onshape group checked, repeat safe.

**`GET /api/configuration/history/<entry>`** (only with Put back): `{"entry",
"configuration"}` in format 2. An `<entry>` not of the save id's form is refused before any
read; a form-valid id the Onshape group has no document for is `404
front.configuration_save_unknown`. The page then sends `PUT` with that document, `based_on`
the current revision, a new `save` and `put_back` the entry. A `409` on it asks the
confirmation again, naming the newer save.

## A plate that is open

- The stored plate (`plates/<plate_id>`) keeps `settings.filament_id` and `settings.profile_id`
  beside the names; `settleChoice` finds by id first, then by name (a plate stored before this
  release has names only). A removed filament falls to the first filament that fits the
  plate's printer profile, as the wider profile catalog's stored plate does.
- The page keeps the configuration it took in `state.configuration`, and a newer read in
  `state.configurationWaiting` (*proposed*) while a slice runs or exists for the plate; the
  result and the Send step show `CONFIG_CHANGED_AFTER_SLICE` (*proposed*) with Slice again,
  which takes the waiting one, as does moving to the Parts, Settings or Layout step. A read
  with a revision equal to the held one changes nothing.
- The plate's printer profile follows the
  [several printers design's rule](2026-12-15-several-printers-design.md); this design states
  none. The page takes the plate size from the table of settings' entry for it, as today.
- The notification for a printer profile the Onshape group no longer slices for is new
  (`CONFIG_PRINTER_GONE`, `CONFIG_NOW_LAID_OUT`, *proposed*); the filament and profile ones
  are today's.

## Error codes

| Code | Status | Kind | When | Retryable |
|---|---|---|---|---|
| `front.configuration_changed` | 409 | Can act on | As today | false |
| `front.configuration_invalid` | 422 | Failure of the service, changed from "Can act on": every case a screen can cause is prevented there, and a person writing by hand reads the `detail` | As today, with rules 7 to 12 | false |
| `front.too_many_requests` | 429 | Can act on, as today | Past 20 saves a minute by one user | true |
| `front.slice_unreachable` (existing) | 503 | Failure of the service, as today | The slice service's check at a save cannot be made | true |
| `front.configuration_save_unknown` | 404 | Can act on | A history entry with no kept document (Put back only); message "That earlier configuration is no longer kept.", remedy "Choose a newer save from the history." | false |

The wizard's sentences (the conflict messages, the screens' reasons, the line after a slice)
go in `wizard/src/sentences.js` and pass `check_user_words.py`. The lines
`configuration_invalid` and `configuration_history_failed` are failures of the service for
the [Sentry design](2026-12-15-sentry-design-details.md) to list.

## Tests

Each at the lowest level that shows it; no joined test is added, since the front server and
the wizard already run joined and nothing here needs real processes to show.

- **Front server, fast suite:** rules 7 to 12 each broken on purpose with its path; the
  conversion on the default and the hand-written example, and a filament split by two
  catalog filaments; derived ids stable across reads and unique on a collision; the storage
  requirement's tests above; `saved` written by the server over a page's; X, then Y, then X
  again by hand and X by Put back, with the Put back's answer lost and repeated: four entries,
  four different revisions; a repeat after another user's save answered `repeated`; a save
  id or entry id of the wrong form (a path separator among them) refused before any read;
  the 101st entry deletes the oldest head and the 21st save the oldest document; an unusable
  document's bytes kept on the first save; the history entry's failure not failing the save;
  each `lines` kind from a pair of documents; printer entries refuse any field but theirs;
  `429` past the limit; the slice service's check called for a save that adds or changes an Onshape group's
  filament profile and `503` with nothing written when it is down; the history route newest
  first; with Put back, the document route and `404`.
- **Wizard, Node:** the area's navigation, Back with and without an unsaved change, Escape
  ignored; a change of current Onshape group closing the area; each Filaments check and limit; the
  three conflict messages from fake answers and Save again applying the one change to the
  new document by id; one save id across the retries of one press, a new one for the next
  press; the plate rules: rename by id, removal before and after a slice, the waiting
  configuration and its line, the user's own save re-slicing; reads at step moves, on
  becoming visible and on opening a menu coalesced, followed by the catalog entries' read;
  no self-reload with an unsaved change; the history lines to sentences, an unknown `what` as
  "Changed <section>.".
- **Wizard, browser:** the gear at 320 px with the longest Onshape group's name and in
  the group details' line; the area and each screen of this design at 320 px, 479/480 px and wide, no
  sideways scroll; keyboard focus in and out.
- **Pictures:** a `look-configuration` target draws the header with the gear and every screen
  of this design at 320 and 480 px for the owner's look (no mockup screen exists to set beside
  them; the nearest is advanced settings).
- **Contracts:** the format 2 examples under `to-be-built/` held by `check_to_be_built.py`
  until built.

**Fakes.** The wizard's fake front servers (`wizard/tests/fakes/`) answer `shape=new`, keep
history entries, can answer the next save `409` after applying another user's document, and
can answer as a front server of before. The front server's fake of the slice service's check
answers yes, a refusal or unreachable. The fake of R2 needs nothing new: conditional writes,
listing and deleting are seen in the R2 calibration run of Sat 2026-12-05.

## Principles the design touches

| Principle | Conforms or amends |
|---|---|
| Standing requirement "Errors": every failure an error report with a test | Conforms: one new code, one code's kind changed, each with its test |
| "Words": no student, mentor or team; "administrator" only where a permission differs | Conforms: no permission differs, so no sentence says "administrator" |
| "Deploys": no user interrupted; a page of the previous version keeps working | Conforms: today's document never written, served to pages and front servers of before; quiet retry against an older front server |
| "Retrying": one policy | Conforms: saves and reads use the page's request module |
| "Supportable from the server" | Conforms: `configuration_edited` kept with the history's lines; history-write failure logged |
| "Tests" | Conforms: no real time, no joined test |
| Architecture, security: every user of an Onshape group may do everything | Conforms; nothing added that tells users of an Onshape group apart |
| Architecture, security: nothing read from the state bucket starts a print | Conforms: the configuration and the history start nothing |
| Owner's direction: printer serial, address and access code never on the server | Conforms: no field holds them, unknown fields are refused (rule 3), printer entries take names only |
| Contract rule: a format raise is served only to a page whose version reads it | Amends, to "a format the page asks for" |

## Adversaries each mechanism defends against

| Mechanism | Adversary | Kept? |
|---|---|---|
| The check of the Onshape group on every configuration and history request (existing) | A signed-in user of another Onshape group | Yes |
| The save id's and entry id's exact form, checked before any read | A signed-in user naming another Onshape group's history file | Yes |
| The conditional save and the conflict message | No adversary: two honest users of one Onshape group at once | Yes, as correctness |
| The history and Put back | No adversary: a user's mistake | Yes, as recovery; nothing in it stops a user of the Onshape group |
| 100 entries, 20 documents, 20 saves a minute, 256 kB | Any signed-in stranger (an Onshape group of one) filling the state bucket or writing to it by a script | Yes |
| The front server deriving the history's lines | No adversary of the Onshape group; it keeps the lines true without trusting page text | Yes, as correctness |

Nothing defends against a user of the same Onshape group or the owner, as the owner directs.

## Assumptions about outside systems

| Assumption | Rests on | Seen or believed | If wrong |
|---|---|---|---|
| R2 refuses a write whose `If-Match` ETag is stale, and keeps the earlier winner | The R2 trial of Sat 2026-12-05 and the calibration run that evening | Seen | Two saves could both succeed and one be lost silently; the conflict message would never show |
| R2 lists a prefix of about 125 files (101 heads, 21 documents, an unusable copy) in one answer | The bucket interface's listing tests in the same calibration run | Seen for listing; that count not tried | Retention could skip some entries; storage grows past its bound |
| Onshape gives a user's name at sign-in and it identifies the person to the Onshape group | The sign-in as built (`/api/me`) | Seen in real Onshape for the owner's account only | The history shows a name other users do not recognise |
| Onshape's right panel can be as narrow as 320 px | The plan's narrowest panel | Believed | The area's rows would wrap; nothing breaks |
| Railway's clock is right to a second or so | Railway's hosting | Believed | Entry times are off by the clock's error; the order of heads by `at` could swap two saves made within that error |

## Differences from the code as built

- `configuration.py`: format 2 at `config-2/<group>.json` and its rules, the conversion,
  `shape=new`, `saved`, the save id and its repeat, the slice service's check, the history
  heads, documents and retention, the unusable copy, the save limit, printer entries; the
  history routes. `_repeated` by bytes is replaced by the save id.
- `records.FORMATS["configuration"]` 1 → 2; a new kind `configuration_history`.
- The wizard: the gear in place of `#config-refresh`; the area, the Filaments, Uploaded files
  and History screens; reads at step moves, on visibility and on opening a menu; ids in the
  stored plate; the waiting configuration and its line; new sentences.
- Contracts: `configuration.md` (format 2, rules 7 to 12, the default in format 2, the
  annotated example; the passages "after the reload glyph" and "A fixed set, until the edit
  screens exist"), `wizard-front-server.md` (the reads, the save, the history routes, the new
  codes, the amended format rule), their examples, `error-report.md` (the codes' kinds).
- Documents rewritten: `front/README.md` "The fixed set, until the edit screens exist" and the
  accepted risk "no second copy" (now: no second copy of the bucket, a history of saves);
  `wizard/README.md` "The current group" (the reload glyph) and the invalidation passage
  ("whatever the configuration changes when it is read again"); `docs/architecture.md` "The
  configuration"; the plan's backlog entry "Edit screens for the configuration", removed when
  built.

## Adversarial review (folded in)

This design was reviewed once on its own and twice as part of the set of six, before the
owner read it, and revised to every finding judged material; the body of both files states
the result. The records:
[the review of this design](../orchestration/before-other-teams/reviews/editing-a-groups-configuration-review.md),
[the review of the six as a set](../orchestration/before-other-teams/reviews/whole-set-review.md),
[the rulings that settled where the six met](../orchestration/before-other-teams/rulings-after-review.md)
and [the check of the revised set](../orchestration/before-other-teams/reviews/whole-set-check-2.md).
