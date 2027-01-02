# Error report

The one shape in which every component reports a failure. A failure that reaches a caller
in any other shape (a bare exception, an exit code, a log line only) is a bug.

## Fields

| Field | Type | Required | Meaning |
|---|---|---|---|
| `code` | string | yes | A stable name for this failure, `component.what`, for example `slice.empty_layers`. Tests and support refer to it. It never changes once released. A user never reads it. |
| `message` | string | yes | What happened, in one sentence a user understands. No codes, no jargon, nothing of the inside of the service ([What a user never reads](#what-a-user-never-reads)). For a failure of the service, exactly [the service's words](#the-services-words). |
| `where` | object | no | What the failure is about, when known. Any of `part` (name), `instance` (name), `other_instance` (the second instance's name, for a failure about two instances, such as two too close together), `height_mm`, `stage`, `missing_parts` (from phase 2, on a plate configuration naming parts the part store does not hold: one object for each missing part, as the plate configuration's contract defines it), and, for `front.configuration_invalid` and `front.configuration_file_invalid` only, `path` (the place in a configuration a rule or the check refused, `filaments.changed[0].profiles.changed[0].layers`), `why` (`"rule"` or `"value"`) and `problem` (the line "<profile> of <filament>: <the check's sentence>"), and, for `delivery.printer_was_removed` only, `printer` (the printer's id). |
| `remedy` | string | yes | What to do next, in one sentence. For a failure of the service, exactly [the service's words](#the-services-words). |
| `action` | string | no | The name of the single action that fixes it, when one exists, for example `enable_supports`. A user interface may offer it as a button. |
| `retryable` | boolean | yes | Whether the same request may succeed if sent again unchanged. |
| `detail` | string | yes | Everything support needs to tell this failure from any other, for the log only: first what went wrong in the component's own words (for a failure of the service, the specific sentence a user is not shown goes here), then the evidence: the tool's own words, the exit code, the figures, the printer's status. Never shown to a user, in any form. May be empty only when there is truly none. |
| `orca_sentence` | string | no | From phase 2: Orca Slicer's own sentence about the failure, exactly as Orca wrote it, as a quotation a user may read ("Object can't be printed for empty layer between 9.9 and 11.34."). Present on `slice.empty_layers` and `slice.empty_layers_with_supports` only, the two failures about a gap with nothing under it, and on those only when Orca wrote such a sentence. At most 300 characters. |

The missing parts of `missing_parts` are defined under
[Parts missing from the part store](plate-configuration.md#parts-missing-from-the-part-store).

## Two kinds of failure

PenguinSlicer is a hosted service, and its sentences are those of one: a user reads what
they can do something about, and nothing of how the service works inside. Every code is of
one of two kinds, listed for each code under [Every code and its kind](#every-code-and-its-kind):

- **A failure the user can act on.** Something about what the user asked for, or about their
  work, their printer or their sign-in: the plate is too large to slice, two instances are
  too close, settings Orca refuses together, a part resting on an edge, a printer not in the
  list, a busy printer, a sign-in that ran out. Its `message` says what is wrong and its
  `remedy` what to change, in words of its own, with no figure of the inside: "This plate is
  too large to slice." says enough, and the memory ceiling behind it goes to the `detail`.
  A figure the user can act on stays: a size limit of a part or a sliced file, a distance
  between instances, a height.
- **A failure of the service.** Something went wrong inside PenguinSlicer that nothing the
  user changes can fix: files that cannot be written, a sliced file that cannot be saved,
  profiles that cannot be read, the slicer missing, not starting, stopped or crashed, a
  request the page should never have sent, a server that does not answer. All of them show
  a user the same `message` and the same `remedy`, [the service's words](#the-services-words);
  each keeps its own `code`, `retryable` and full `detail`, so that the log alone tells them
  apart.

A code whose cases fall in both kinds is listed with the case that decides; the only one is
`slice.part_missing`.

## The service's words

Every component gives every failure of the service exactly these two sentences, character
for character:

| Field | Words |
|---|---|
| `message` | Something went wrong inside PenguinSlicer. |
| `remedy` | Tell PenguinSlicer developers what you were doing when it happened. |

They name PenguinSlicer developers and give no means of reaching them: no address, page or
link. They never offer to try again, nor hint at it, since for many of these failures trying
again cannot help; they say the failure was PenguinSlicer's, and they name no component
and never blame the user. A user interface offers to try again only where it can: for a failure of the service
with `retryable` true, by its button (**Slice again** on the Preview step) or by its quiet
retry; for one with `retryable` false, by no button at all.

## What a user never reads

No `message` or `remedy`, of either kind and of any component, says anything of these. They
go to the `detail`, and so to the log, for whoever runs PenguinSlicer:

- disk space, a full disk, or a figure of disk;
- working files or folders, a scratch folder, the part store, a store or bucket, or a
  file of the service's own being written or read;
- a memory figure or a memory ceiling, or that memory ran out;
- that the server or the service needs fixing, or needs anything;
- what crashed, stopped, started or was killed, or which process did, and when a server
  started (the one exception is "The slicer is restarting." of `slice.stopping`, where the
  user waits);
- the slicer's settings files or profiles being unreadable or missing;
- a request "not offered", an unknown path or method, and any word of HTTP: a status, a
  header, a method, a path, `Content-Length`; and the word "request" itself, in any sense,
  so that a check over the words needs no judgement of the sense (a sentence about what
  the page asked too often says "questions", "sends" or "changes");
- a code, of PenguinSlicer's or of Orca's, an exit status or a signal;
- the name of a component, a route, a setting of the service, or a function;
- the words of before the printer connector's rename: its old name, "the PenguinSlicer
  program", "PenguinSlicer's printer program", or the computer it runs on placed by its
  distance from the printer ([Rules](#rules)). A sentence says "the printer connector" and
  "the computer running the printer connector", never "the computer the printer
  connector runs on";
- asking an administrator ("Ask an administrator to …"): an administrator is every user of
  an Onshape group, so the reader is told directly what to do ("Restart the printer connector").

A sentence may still say "the slicer" for what slices a plate and "the server" for
PenguinSlicer's end of the connection, as in a busy slicer or a server being slow, where
the user can wait.

## Details

A user interface folds under **Details** only what a user can use, and nothing of the inside:

- on `slice.empty_layers` and `slice.empty_layers_with_supports`, `orca_sentence`, marked as
  Orca's, beside the slice service's own words of where to look on the part
  ([Orca's own sentence under Details](../wizard/README.md#orcas-own-sentence-under-details));
- on a print that ended, from phase 5, the layer it reached, the printer's stages it passed
  and the fault's code (`printer_fault.code`), from its final report
  ([the codes of the printer requests](wizard-front-server.md#the-codes-of-the-printer-requests)).

Nothing else is ever under Details: not the `detail`, not the `code`, not a time, an id or
an exit status. A failure of the service has no Details.

## The incident on the log line

The error report itself never changes for Sentry. The log line a component writes for a
failure whose row can make a Sentry error ([Sentry's kinds and attributes](sentry-events.md))
carries `incident`, 12 lowercase hexadecimal digits, the same id as on the Sentry error, whether
or not a limit then holds that error back. The kinds the senders read are those of
[Every code and its kind](#every-code-and-its-kind): the slice service's table of codes and the
wizard's are held to them by `contracts/scripts/check_user_words.py`.

## Every code and its kind

Every code a component can produce, with its kind. "Can act on" is a failure the user can
act on; "The service's" is a failure of the service, whose `message` and `remedy` are
[the service's words](#the-services-words). The sentences of each code are in its
component's details file; where a sentence that a user can act on would otherwise carry a
figure of the inside, its words are given here.

### The slice service's

| Code | Kind | Note |
|---|---|---|
| `slice.no_user_key` | The service's | A fault of the front server's |
| `slice.bad_plate_configuration` | The service's | The page made the plate configuration; nothing on the plate fixes a malformed or oversize one |
| `slice.too_many_instances` | Can act on | |
| `slice.too_many_parts` | Can act on | |
| `slice.unknown_printer` | Can act on | |
| `slice.profiles_not_offered` | Can act on | |
| `slice.bad_overrides` | Can act on | For a setting the table of settings does not hold, the sentence is "The setting <its label, or its name when it has none> cannot be changed here." and the reason (programmatic, not offered, a filament or printer setting) goes to the `detail`; a value that does not fit keeps its sentence. For one part's own setting the sentence follows "<part> has a setting that cannot be used.", or is "<part> cannot have its own <setting>, which applies to everything printed together.", and `where.part` names the part |
| `slice.bad_filament_overrides` | Can act on | "The filament setting <name> cannot be changed here." for a setting not offered (the reason in the `detail`), or a value's sentence as for `slice.bad_overrides`, naming the setting by Orca's full label where it has one ("Nozzle temperature must be at most 350, not 2400."); its remedy and `action` are `slice.bad_overrides`' |
| `slice.unknown_filament` | Can act on | "PenguinSlicer does not have the filament <alias> for this printer." / "Choose a filament from the list." |
| `slice.setting_past_printer_limit` | Can act on | Only in a problem of the slice service's check for one printer type and nozzle: "<setting> must be at most <limit> on a <model> with a <d> mm nozzle, not <value>." / "Change that setting, or choose another printer." |
| `slice.profile_unreadable` | The service's | |
| `slice.part_missing` | Can act on, with `where.missing_parts`; the service's, without | With `missing_parts` the page sends the parts again and the user sees nothing; the `message` is "2 of this plate's parts must be sent again." (or "One of this plate's parts must be sent again."), which says nothing of where the parts were kept |
| `slice.bad_units` | The service's | The page always sends the units |
| `slice.part_unreadable`, `slice.part_not_binary`, `slice.part_too_small`, `slice.part_no_volume`, `slice.part_too_large` | Can act on | |
| `slice.part_too_detailed` | Can act on | The size refused before the body is read is said by [the rule for sizes](README.md#sizes-a-user-reads): "This part is too detailed to print here: it is larger than 7.5 MB." |
| `slice.placement_off_plate`, `slice.placement_too_tall`, `slice.placement_too_close` | Can act on | |
| `slice.busy` | Can act on | The user waits and slices again |
| `slice.stopping` | Can act on | Shown as waiting while the page submits again by itself |
| `slice.scratch_unwritable` | The service's | `retryable` true |
| `slice.orca_missing`, `slice.orca_unstartable` | The service's | |
| `slice.timeout` | Can act on | Fewer instances, or a simpler part |
| `slice.cancelled` | The service's | Never shown: its report carries no error report but `cancel_reason` |
| `slice.out_of_memory` | Can act on | The `message` is "This plate is too large to slice.", with no figure; the measured peak and the ceiling go to the `detail` |
| `slice.orca_crashed` | The service's | |
| `slice.orca_killed` | The service's | `retryable` true |
| `slice.orca_too_close`, `slice.crosses_edge`, `slice.empty_layers`, `slice.empty_layers_with_supports`, `slice.no_layers`, `slice.print_empty`, `slice.nothing_on_plate`, `slice.rests_on_an_edge`, `slice.left_off_plate` | Can act on | |
| `slice.orca_failed` | Can act on | Another orientation or other settings may help. Its `message` is the slice service's own sentence and holds no words of Orca's: the warnings Orca's debug log holds go to the `detail` only, as the rule [Orca's words reach a user in one place only](#rules) asks |
| `slice.no_output`, `slice.unreadable_output`, `slice.no_gcode` | The service's | `retryable` true |
| `slice.output_unwritable` | The service's | |
| `slice.output_too_large` | Can act on | Its limit reads "50 MB" |
| `slice.unknown_job`, `slice.not_ready`, `slice.file_gone`, `slice.bad_request` | The service's | Answered to the front server, which reaches a page with codes of its own |
| `slice.unexpected` | The service's | |

A part refused when it is uploaded keeps the remedies about adding the part again for the
codes a user can act on; an upload's failure of the service gets the service's words too.

### The front server's

| Code | Kind | Note |
|---|---|---|
| `front.not_signed_in`, `front.sign_in_refused`, `front.sign_in_failed`, `front.sign_in_limited` | Can act on | |
| `front.onshape_unreachable` | Can act on | Onshape's, not PenguinSlicer's: the user waits |
| `front.sign_in_renewing` | Can act on | From phase 4: a quiet retry first; the user waits |
| `front.group_not_allowed`, `front.configuration_changed` | Can act on | |
| `front.configuration_invalid` | The service's | Every case a screen can cause is prevented there, so one that still arrives is a failure of the service; the rule and the path go to the `detail` and `where.path` |
| `front.configuration_save_unknown` | Can act on | "That earlier configuration is no longer kept." / "Choose a newer save from the History." |
| `front.configuration_file_invalid` | Can act on | "<file name> is not a PenguinSlicer configuration, so nothing was put back." (`where.why` `"rule"`) or "<file name> holds a value PenguinSlicer does not accept, so nothing was put back." (`where.why` `"value"`, with `where.problem`), each with "Choose another file, or put back a save from the History." |
| `front.not_from_wizard` | The service's | |
| `front.sign_in_unavailable` | The service's | The reduced form: signing in not set up |
| `front.slice_unknown`, `front.sliced_file_expired` | Can act on | Slice again |
| `front.sliced_file_not_ready` | The service's | A fault of the page |
| `front.sliced_file_too_large` | Can act on | "This plate's sliced file would be larger than 50 MB." |
| `front.delivery_unknown` | Can act on | |
| `front.slice_unreachable`, `front.state_bucket_unreachable`, `front.unexpected` | The service's | `retryable` true: a quiet retry first |
| `front.too_many_requests`, `front.too_many_streams` | Can act on | |
| `front.too_many_reports` | The service's | Never shown: the page drops the report |
| `front.bad_request`, `front.no_such_request` | The service's | |

### The Onshape integration's

From phase 4. The front server writes these, in answer to a pick, on behalf of the Onshape
integration; their sentences are the only ones that name Onshape. Their statuses and
sentences are in
[the Onshape integration and the front server](onshape-front-server.md#the-refusals).

| Code | Kind | Note |
|---|---|---|
| `onshape.export_failed`, `onshape.not_a_solid`, `onshape.standard_content`, `onshape.part_too_detailed`, `onshape.document_not_readable` | Can act on | The part is mended, or shared, in Onshape |
| `onshape.pick_unreadable` | Can act on | The user clicks again; it is also a fault to fix, which its line says |
| `onshape.still_reading` | Can act on | Nothing: the page sends the same pick again by itself and never shows it |
| `onshape.path_not_followed` | Can act on | The user clicks the part in its own Part Studio; clicking again in the assembly cannot help. It is also a fault to fix, which the pick's line `walk` says |
| `onshape.unreachable`, `onshape.asked_too_often` | Can act on | Onshape's, not PenguinSlicer's: a quiet retry first, after the wait Onshape asked for |
| `onshape.took_too_long` | Can act on | `retryable` true, and never retried by the page by itself |
| `onshape.allowance_spent` | The service's | The year's allowance of calls to Onshape is spent; said only in the `detail` |

### Printer delivery's

Every `delivery.*` code is one the user can act on, since each is about the printer, the
printer connector or the user's print, except `delivery.request_too_large`, a failure of
the service. Their sentences are in
[printer delivery's details](../delivery/README-details.md#error-reports). Six of them are
never sent to a page: the codes of the connection check, `delivery.check_unreachable`,
`delivery.check_system_in_the_way`, `delivery.check_secure_connection`,
`delivery.check_access_code`, `delivery.check_no_message` and `delivery.check_file_port`,
one for each of its steps, shown with their sentences on the printer connector's own
screen ([the connector and the relay](connector-relay.md#post-printerconnectortelemetry)).
Among them, the codes of what the plate needs against the printer and of the filament
source: `delivery.nozzle_mismatch`, `delivery.filament_source_gone`,
`delivery.filament_source_empty`, `delivery.filament_source_unnamable` and
`delivery.filament_source_empty_at_start`; the sentences of those a page meets, and when each
is met, are in [the page's contract](wizard-front-server.md#get-apiprinter--the-printers-status).
Among them too, the four codes of a connection change, each answered to
`POST /api/printer/connection-change`
([the page's contract](wizard-front-server.md#a-printer-that-cannot-be-connected-to)):
`delivery.printer_unknown`, `delivery.connection_change_unavailable`,
`delivery.access_code_invalid` and `delivery.address_invalid`, with their sentences in
printer delivery's details and their examples beside the page's
(`printer-connection-change-*.json`). No field of these four, the `detail` included, ever
holds the access code or the address a user entered, or the access code's length: the
`detail` names the rule the value broke.

Four codes have a second form for a Prusa, where the first names something of a Bambu Lab printer:
`delivery.upload_failed`, `delivery.start_timeout`, `delivery.address_invalid` and
`delivery.model_cannot_be_sent_to`. `delivery.upload_failed` has two more for a Prusa with its own PrusaLink: one
without a Raspberry Pi, and, when the printer answered 507, "The printer could not store the file." /
"Check that a USB drive is in the printer and has room, then send the print again." For a Bambu Lab
printer it has two more, by the printer's own answer: "The printer's storage is full." / "Delete files
from the printer, then send the print again." when it answered that it has no room, and, when a model that
prints only from a storage card could not make the file, "The printer could not store the file." / "Check
that a microSD card is in the printer and has room, then send the print again."

No field of `delivery.username_invalid` and `delivery.password_invalid`
holds any part of the value, or its length.

The codes of several printers and other Bambu Lab models, each one the user can act on, with
the sentences printer delivery writes. A sentence that names a printer, a printer connector or
the user who removed one has a form without the name for when the name is not known ("This
printer was removed before the print started."). `delivery.already_paired` and
`delivery.unpair_while_printing` belong to `POST` and `DELETE /api/printer/pairing`, which a
front server of now answers `404 front.no_such_request`: no relay of now sends them, and a page
keeps reading them from a front server of before.

| Code | Kind | Note |
|---|---|---|
| `delivery.connector_name_taken` | Can act on | "The configuration already has a printer connector named <name>." / "Choose another name." |
| `delivery.printer_name_taken` | Can act on | "The configuration already has a printer named <name>." / "Choose another name." |
| `delivery.name_invalid` | Can act on | By the rule broken, named in the `detail`: "A name has 1 to 40 characters." / "Type a shorter name."; "A name cannot be empty." / "Type a name."; "A name cannot hold that character." / "Type the name again without it." |
| `delivery.serial_invalid` | Can act on | "A serial number has 8 to 32 letters and digits." / "Copy it again from the printer's screen." No field holds any part of the typed value |
| `delivery.connector_unknown` | Can act on | "This printer connector is no longer in the configuration." / "Look at the list of printers again." |
| `delivery.connector_offline` | Can act on | "The printer connector <name> is offline." / "Start it, then press Add printer again." `retryable` true. For a camera picture the second is "Start it, then take the picture again." |
| `delivery.nozzles_invalid` | Can act on | "A printer has at least one nozzle, each of a size and flow PenguinSlicer slices for." / "Look at the list of nozzles again." |
| `delivery.values_no_answer` | Can act on | "<connector name> did not answer." / "Try again in a moment." `retryable` true |
| `delivery.camera_none` | Can act on | "PenguinSlicer cannot show the camera of <name>." / "Check the printer in person." |
| `delivery.camera_off` | Can act on | "<name> is not sharing its camera." / "On the printer's touchscreen, turn on LAN Only Liveview." |
| `delivery.picture_unknown` | Can act on | "This picture is no longer kept." / "Take a new picture." `retryable` true; the page asks for a new one by itself first |
| `delivery.picture_failed` | Can act on | "The printer connector could not get a picture from <name>." / "Try again in a moment." `retryable` true |
| `delivery.picture_format` | Can act on | "The camera of <name> sends pictures PenguinSlicer cannot show yet." / "Check the printer in person." |
| `delivery.printer_removed` | Can act on | A delivery job's final report, by the `detail` (`not_started`, `starting`, `printing`): "<remover> removed <name> before the print started." / "Choose another printer, then send again."; "<remover> removed <name> as the print was starting." / "Check the printer's screen to see whether it started."; "<remover> removed <name>, and PenguinSlicer no longer follows this print." / "Check the printer's screen to see how it ends." For a removed printer connector, <name> is "the printer connector <its name>" |
| `delivery.printer_moved` | Can act on | A delivery job's final report when its printer's connector was moved to another configuration, by the `detail` (`not_started`, `starting`, `printing`): "<mover> moved <name> to another configuration before the print started." / "Send it again."; "<mover> moved <name> to another configuration as the print was starting." / "Check the printer's screen to see whether it started."; "<mover> moved <name> to another configuration, and PenguinSlicer no longer follows this print." / "Check the printer's screen to see how it ends." |
| `delivery.stop_after_removal` | Can act on | A print stop's `error`, its state `lapsed`: "<remover> removed <name> before the stop reached it." / "Stop the print on the printer's screen." |
| `delivery.printer_was_removed` | Can act on | "<remover> removed <name>." / "Choose another printer, then send." (a rename or an addition: "Look at the list of printers again."); `where.printer` names the printer |
| `delivery.too_many_printers` | Can act on | "The printer connector <name> already serves 10 printers." / "Remove one before adding another." |
| `delivery.too_many_connectors` | Can act on | "The configuration already has 20 printer connectors." / "Remove one before pairing another." |
| `delivery.printer_not_named` | Can act on | "The configuration has several printers, and this page did not say which." / "Reload the page to choose a printer." |
| `delivery.connector_needs_restart` | Can act on | A delivery job's final report: "The print did not start, because the printer connector needs a restart to take PenguinSlicer's update." / "Restart the printer connector on its computer, then send again."; and the three values asked of a printer connector that cannot be asked (`409`, at once): "The printer connector <connector name> needs a restart to take PenguinSlicer's update." / "Restart it on its computer, then try again."; and a camera picture asked of one started before it could take pictures (`409`): "The printer connector <connector name> needs a restart before it can take pictures." with the same remedy; and a send of parts sliced for another build plate than Textured PEI to one that cannot name it (`409`): "The printer connector <connector name> needs a restart before it can print on the build plate these parts were sliced for." / "Restart it on its computer, then send again." |
| `delivery.printer_unknown` | Can act on | "This printer is no longer in the configuration." / "Choose another printer." |
| `delivery.model_cannot_be_sent_to` | Can act on | By the `detail`: `model_not_known` "<name> has not told PenguinSlicer which Bambu Lab model it is."; `model_disagrees` "PenguinSlicer cannot tell which Bambu Lab model <name> is."; `two_nozzles` "PenguinSlicer cannot slice for or send to a printer with two nozzles yet."; `slicing_only` "PenguinSlicer cannot send to a <model> yet."; `not_in_catalog` "PenguinSlicer does not slice for a <model> yet."; each with "Choose another printer." |
| `delivery.plate_for_another_model` | Can act on | "These parts were sliced for a <model sliced for>, and <name> is a <model>." / "Slice them again for <name>, then send." |
| `delivery.storage_card_missing` | Can act on | "<name> has no storage card in it." / "Put a microSD card in the printer, then send again." |
| `delivery.storage_card_problem` | Can act on | "<name> reports a problem with its storage card." / "Check the card in the printer, then send again." |
| `delivery.start_refused_unverified` | Can act on | A delivery job's final report: "<name> refused to start the print. It answered that it could not verify where the command came from." / "Check that LAN Only Mode and Developer Mode are on, then send again." |
| `delivery.connector_lacks_kind` | Can act on | "The printer connector <connector> cannot add a Prusa printer yet." (an addition), "… cannot use a Prusa printer yet." (every other); of any model but the MK3S+ with its name, "cannot add a Prusa MK4S yet." The `remedy` by the word in the `detail`: `restart` "Restart it on its computer, then add the printer again." (or "then send again.", "then try again."); `not_out` "The printer connector for a Mac that can is not out yet. Choose another printer until it is." (by the system: "a Windows computer", "a Linux computer"); `not_known` "Restart it on its computer. If that does not help, the printer connector that can is not out yet for that computer." |
| `delivery.username_invalid` | Can act on | "That is not a username PrusaLink can have." / "Type the username that opens the PrusaLink page of the printer." |
| `delivery.password_invalid` | Can act on | "That is not a password PrusaLink can have." / "Type the password that opens the PrusaLink page of the printer." |
| `delivery.signed_commands_possible` | Can act on | A printer's warning (`printer_warnings`), never a refusal: "<name> may not take commands from PenguinSlicer.", and on the page "If the print does not start, check that LAN Only Mode and Developer Mode are on." |
| `delivery.already_paired` | Can act on | Never shown: no relay of now sends it (the pairing routes of a front server of before) |
| `delivery.unpair_while_printing` | Can act on | Never shown: no relay of now sends it (the pairing routes of a front server of before) |

### The wizard's own

The wizard's own codes, whose cases and sentences are in
[its details file](../wizard/README-details.md). A code that can be either the user's file or
a fault of the page is split by its cause: the user's file keeps the code, and a fault of the
page is reported under the page's own code of the service (`wizard.layout_failed` for the
layout's worker, `wizard.preview_failed` for the layer preview's).

| Code | Kind | Note |
|---|---|---|
| `wizard.bad_answer` | The service's | An answer of the front server the page cannot read |
| `wizard.file_unreadable` | Can act on | The browser cannot read the file the user chose (moved, deleted or unreadable on the user's computer): check the file and add it again |
| `wizard.part_not_drawable` | Can act on | Only for the file itself: not a binary STL the reader can read, over the part's limits, or a part with no volume to show (flat, a line, a point). A failure of the worker or of the page's code while reading it is `wizard.layout_failed` |
| `wizard.part_over_size` | Can act on | The file's size and the limit by [the rule for sizes](README.md#sizes-a-user-reads): "bracket.stl is 7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added.", with no triangle count |
| `wizard.too_many_parts`, `wizard.too_many_instances` | Can act on | |
| `wizard.setting_refused` | Can act on | A setting's value that does not fit |
| `wizard.plate_not_ready` | Can act on | A filament or profile the configuration no longer offers: choose another on the Settings step; or a profile an Onshape group added that holds a setting PenguinSlicer no longer has, or a value it no longer takes, refused before the plate is sent: choose another profile, or drop the setting on the profile's screen in the configuration (a built-in default profile is never refused this way) |
| `wizard.plate_configuration_over_size` | The service's | As `slice.bad_plate_configuration`: the page's plates always fit, so a larger one is the page's fault |
| `wizard.layout_failed` | The service's | `retryable` true: reloading the page keeps the plate |
| `wizard.preview_failed` | The service's | `retryable` true: reloading the page keeps the plate |
| `wizard.preview_unreadable` | The service's | The sliced file cannot be read to draw its preview. `retryable` true: a new slice may help, so the wizard offers **Slice again** |
| `wizard.preview_not_drawable` | Can act on | The browser draws no 3D: turn on hardware acceleration, or use another browser |

`wizard.geometry`, `wizard.parts` and `wizard.settings` are not codes: they are names the
running wizard exports for its tests.

### Claude's

What a tool answers Claude with ([Claude and PenguinSlicer](claude.md#a-refusal)), beside the codes
above, which Claude gets as the page does. The page is never answered with one. Claude passes the
sentences on to the user, so they hold to the same [rules](#rules). The front server's are in
`front/src/penguin_front/errors.py`, the plate engine's in `wizard/src/sentences/tool-sentences.js` and
`print-tool-sentences.js`.

| Code | Kind | Note |
|---|---|---|
| `claude.not_found`, `claude.not_let_in`, `claude.open_penguinslicer` | Can act on | |
| `claude.not_connected`, `claude.bad_code`, `claude.connected_to_another` | Can act on | Of connecting by a code ([Connecting by a code](claude.md#connecting-by-a-code)) |
| `claude.too_many_codes` | Can act on | `retryable` true |
| `claude.busy`, `claude.took_too_long` | Can act on | `retryable` true |
| `claude.engine_stopped` | Can act on | `retryable` true. It is also a fault to fix, so it goes to Sentry. In `start_print` its sentence says to look whether the print started |
| `claude.plate_changed` | Can act on | `retryable` true. The plate as it is now is beside the error |
| `claude.no_upload` | Can act on | A sentence for each case: a second file, an address no longer good, a file too large, another file than the one announced |
| `claude.part_too_heavy` | Can act on | It is also a fault to fix, so it goes to Sentry |
| `claude.bad_input`, `claude.ambiguous_name`, `claude.no_such_name`, `claude.choose_source` | Can act on | The last three carry `found`, the list to choose from |
| `claude.design_unreadable`, `claude.design_too_large`, `claude.design_empty`, `claude.units_needed` | Can act on | |
| `claude.slice_not_current`, `claude.cannot_print_now` | Can act on | What the page's Send step says while Send is off |
| `claude.person_answers_warning` | Can act on | Claude never passes over a printer's warning ([A printer's warning](claude.md#a-printers-warning)) |
| `claude.print_not_there`, `claude.print_cannot_stop`, `claude.print_not_followed` | Can act on | |
| `claude.unexpected` | The service's | The refusal carries `incident` |

## Actions

The names an error report's `action` may carry, and what a user interface does with each. An
action's name is never renamed once released; a new one is added here in the commit that
makes a component send it. A user interface that does not know an action offers no button for
it and shows the report as it would without one.

| Action | Sent by | Means | What the wizard does |
|---|---|---|---|
| `enable_supports` | The slice service | Turning supports on would fix it | Offers **Turn on Supports and slice again** |
| `refresh_parts` | The slice service | The parts must be sent again | On `slice.part_missing` with `missing_parts`, uploads the listed parts again and submits again, showing nothing; on any other code it offers no button of its own |
| `arrange` | The slice service | Moving the instances apart, or onto the plate, would fix it | No button of its own: its Back to Layout, where Arrange is |
| `choose_orientation` | The slice service | Laying the part another way would fix it | No button of its own: its Back to Layout |
| `choose_profiles` | The slice service | Choosing other profiles or settings would fix it | No button of its own: its Back to Settings |
| `lower_quantities` | The slice service | Fewer instances on the plate would fix it | No button of its own: its buttons for the code, below |
| `slice_again` | Printer delivery, from phase 5 | The plate must be sliced again before it can be sent | Offers **Slice again** |
| `cancel` | Printer delivery, from phase 5 | The delivery job has not been started and can still be cancelled (on `delivery.not_started`) | Offers **Cancel sending** while the print card offers it |

## Codes a user interface acts on

A user interface shows any code's `message` and `remedy`, and never acts on a code it does
not know beyond showing it. The wizard chooses its buttons, and whether it submits again by
itself, by these codes, so each is never renamed once released
([When a slice fails](../wizard/README-details.md#when-a-slice-fails)):

| Code | What the wizard does |
|---|---|
| `slice.part_missing` | With `where.missing_parts`: uploads those parts and submits again, showing nothing. Without: a failure of the service |
| `slice.busy` | An amber message with Slice again; never submits again by itself |
| `slice.stopping` | Shows the slice as waiting while the slicer restarts and submits again by itself, for up to 300 seconds |
| `slice.empty_layers` | Turn on Supports and slice again; Back to Layout; Orca's sentence under Details |
| `slice.empty_layers_with_supports` | Back to Parts; Orca's sentence under Details |
| `slice.timeout` | Slice again; Back to Parts |
| `slice.orca_failed` | Slice again; Back to Layout |
| `slice.rests_on_an_edge` | Back to Layout, as its action `choose_orientation` asks, and no Slice again, since the same plate would fail the same way. The wizard does not offer a hull face on which a part rests on no face of its own by the default first layer, but the code still comes for a plate it laid out: on a bounding-box patch, which that rule does not test; with a first layer set wider or lower than the default's; on a face within a few hundredths of a millimetre of the rule's threshold, where the wizard's measure and the slice service's differ; and from a plate laid out by another page version |
| `slice.out_of_memory`, `slice.output_too_large` | Back to Parts, and no Slice again, since the same plate would fail the same way |
| `slice.placement_off_plate`, `slice.placement_too_tall`, `slice.placement_too_close`, `slice.orca_too_close`, `slice.crosses_edge`, `slice.nothing_on_plate`, `slice.left_off_plate`, `slice.too_many_instances`, `slice.too_many_parts`, `slice.part_too_large` | Back to Layout |
| `slice.unknown_printer`, `slice.profiles_not_offered`, `slice.bad_overrides`, `slice.bad_filament_overrides`, `slice.unknown_filament`, `slice.setting_past_printer_limit` | Back to Settings |
| `slice.no_layers`, `slice.print_empty` | Back to Parts |
| `front.sliced_file_too_large` | As `slice.output_too_large` |
| Every failure of the service ([Every code and its kind](#every-code-and-its-kind)) on a slice | The service's words; **Slice again** when `retryable` is true, and no button when it is false; no Details |
| Every failure of the service on an upload | The service's words in the notification; the part is not added |

## Rules

- `message` and `remedy` are complete sentences and never blame the user.
- `remedy` never proposes an action that cannot help.
- **What happened comes first, with a clear subject.** A `message` opens with what failed or
  what is being waited for, and its subject is a thing the user knows: the printer, the part,
  the plate, the sign-in ("Cannot reach the printer", not "X does not answer Y"). The printer
  connector is the subject when it acts; its computer is named only where something must be
  checked on it, as "the computer running the printer connector".
- **A sentence says what the code knows, and nothing more.** A silence is said of the
  component that went silent (the printer connector, not the printer). A cause is given only
  when the code that writes the sentence knows it; a likely cause it does not know is
  written as one thing to check that is true whatever the cause ("Check that the computer
  running the printer connector is on and online"), never as what happened.
- **A remedy is a thing to do that can help, and says where.** "Look at the printer's
  screen", not "Check the printer". The same check is worded the same way in every
  component ("Check that the printer is on and connected to the same network as the
  computer running the printer connector"). A remedy that only repeats the message, and a
  message that is only a remedy, are faults. The reader is told what to do, never to ask
  an administrator ([What a user never reads](#what-a-user-never-reads)); "someone at the
  printer" stays, for a thing done at the printer, which may be elsewhere.
- **The printer connector's computer is placed by its network, never by its distance from
  the printer.** What matters is that the computer is on the same network as the printer
  and can reach it there, wherever it stands, so a sentence says that ("the computer
  running the printer connector", "on the same network as the printer"). No sentence says
  the computer, or the printer connector on it, is beside, next to, near, nearby, close to,
  by or at the printer or the printers. "At the printer" stays for a person doing a thing
  there ("someone at the printer", "stopped at the printer"), and "by the printer" for what
  the printer does ("reported by the printer").
- **"Plate" is not the user's word for the user's work.** A sentence speaks of the parts
  and of what "can be printed together" ("Up to 150 can be printed together"), and the
  button that empties the work says "Remove all parts". A few built sentences still say
  "plate", such as "8 parts, 16 instances on one plate." and "This plate is too large to
  slice."; rewording them, and a check that refuses the word, wait in
  [the backlog](../docs/plans/penguin-slicer-plan.md#plate-in-the-users-words). A new
  sentence does not say it.
- **"Onshape group", never "group" alone.** The users who share a configuration and a printer
  are an Onshape group in every sentence a user reads. A sentence that can also show for the
  user's own configuration, Only me, names the configuration instead, and no other user ("The
  configuration has no printer yet.").
- **A name stands as it is, never in quotation marks.** A printer's, a printer connector's or
  a part's name is written plainly ("Unpair Shop H2S in the printer details first"), with no
  straight or typographic quotation marks around it or any other words.
- **A first meeting with a term explains it.** A sentence a user may read before ever
  setting up a printer connector says what one is, or sits beside a link that does ("How to
  pair a printer").
- **Short, and plain.** A `message` is one sentence of at most about 25 words; a `remedy` is
  one sentence, or two where the second is a condition or a later step ("Send the print
  again. If it fails twice, …"). Neither holds a contraction: "Cannot", "is not", never
  "Can't", "isn't".
- **Said as a support engineer would say it aloud** to someone at the printer: the actor is
  named and does a plain thing, in the words people use (offline, online, connect, rejected,
  turned off, restart, network, access code). No passive that hides the actor, no thing given
  a will, no description of the mechanism, and no colon, semicolon or "so" gluing two clauses
  where two short sentences do. "No news from the printer connector for 7 minutes" becomes
  "The printer connector has been offline for 7 minutes."; "Cannot reach the printer: the
  printer connector is running, but…" becomes "Cannot reach the printer. The printer
  connector is running, but…"; "…went silent for 7 minutes, so the print was given up" becomes
  "…went offline for 7 minutes. The print was cancelled before it started."
- `message` and `remedy` hold nothing listed under [What a user never reads](#what-a-user-never-reads);
  a failure of the service holds exactly [the service's words](#the-services-words).
- `detail` is captured before any cleanup removes its source.
- No field ever holds a secret: no token, access code or pairing code.
- **Orca's words reach a user in one place only.** `detail` is never shown to a user; a
  user interface shows `message`, `remedy` and the button for `action`. The one exception
  is `orca_sentence`: on the two failures that carry it, a user interface may show it
  under the folded Details of the failure, marked as Orca's ("Orca Slicer: Object can't be
  printed for empty layer between 9.9 and 11.34."), as text, and nowhere else
  ([Orca's own sentence under Details](../wizard/README.md#orcas-own-sentence-under-details)).
  No other field and no other code carries words of Orca's for a user, with one more
  place, the printer's own words for a fault (below). The slice service's
  check against the real Orca pins the wording of that sentence, so a new Orca version that
  changes it is noticed before any user sees the change.
- **The printer's own words for a fault**, from phase 5. A failed print, and a print waiting
  for a person, carry the printer's fault as `printer_fault`: its code, and the printer's own
  sentence for it, which the relay looks up by code in the table of fault messages that Orca
  ships for the printer's model. That sentence is the printer's, not Orca's and not
  PenguinSlicer's: it is never an error report's `message`, `remedy` or `detail`. A user
  interface quotes it, marked as the printer's ("The printer says: \"No print plate detected.
  Please make sure it is placed correctly.\" (0500-8061)"), and shows it as its characters.
- Every `code` a component can produce is listed in that component's details file, and each has a
  test that produces it on purpose; each of the two codes that carry `orca_sentence` has a
  test that it carries it, and the other codes a test that they do not. Each component also
  has a test over every code it produces: a failure of the service carries exactly the
  service's words, and no other `message` or `remedy` holds a word of
  [What a user never reads](#what-a-user-never-reads).
- The contract checks itself:
  [contracts/scripts/check_user_words.py](scripts/check_user_words.py), standard library
  only, fails when a code the wizard's source names has no kind under
  [Every code and its kind](#every-code-and-its-kind), when an example of a failure of the
  service does not carry exactly the service's words, when any other example's `message`
  or `remedy` holds one of the unambiguous words of
  [What a user never reads](#what-a-user-never-reads), or when any example's `message` or
  `remedy`, of either kind, holds a word of before the connector's rename (the script's
  `NOT_THE_CONNECTORS_WORDS`: the connector's old name, "the PenguinSlicer program",
  "PenguinSlicer's printer program", or the computer placed by its distance from the
  printer, as the rule above lists the words), when any
  example's `message`, `remedy` or hint holds a retired phrase (the script's
  `RETIRED_PHRASES`: "the computer the printer connector runs on", asking an administrator,
  "the PenguinSlicer team"), a contraction, "group" or "groups" not right after "Onshape ",
  or words in quotation marks, and when the code that writes a user's sentences (the
  script's `SENTENCE_SOURCES`) holds a retired phrase, or a string literal there that is not
  a name says "group" alone, but for the exceptions the script's `GROUP_ALLOWED` names, each
  with its reason (a detail, a log line, a header's name). Contractions and quotation marks
  are checked in the examples only, since Orca's and the printers' own words, quoted in the
  code, hold them.
  Printer delivery's fast suite runs the script's check over the repository's examples,
  and over a copy with one such word planted; the front server's runs its `--self-test`,
  which plants each retired phrase and a contraction and checks that each is refused.

## Examples

See [examples/error-report-orca-sentence.json](examples/error-report-orca-sentence.json),
a gap with nothing under it as the slice service reports it, with Orca's own sentence;
[examples/error-report.json](examples/error-report.json), the same failure as it was
reported before phase 2, without `orca_sentence`, kept as the earlier form; and
[examples/error-report-parts-missing.json](examples/error-report-parts-missing.json), a
plate configuration naming parts the part store no longer holds; and, from phase 2, the two
refusals for size that the front server makes itself with the slice service's words,
[examples/error-report-part-over-size.json](examples/error-report-part-over-size.json) and
[examples/error-report-plate-configuration-over-size.json](examples/error-report-plate-configuration-over-size.json):
the slice service's suite and the front server's each assert that their answer equals the
file. [examples/error-report-rests-on-an-edge.json](examples/error-report-rests-on-an-edge.json)
is the slice service's answer when the real Orca refuses the bracket laid on the face of its
hull across the L's open corner; the slice service's real-Orca suite asserts that its report
equals the file but for Orca's own lines of the detail, and its fast suite that every field but
the instance's name and the detail is what its code gives.
[examples/error-report-service.json](examples/error-report-service.json) is a failure of the
service as the slice service reports it, `slice.orca_killed`: the service's words, and what
went wrong only in the `detail`; the slice service's suite asserts that its report for that
failure equals the file but for the evidence after the detail's first line.
