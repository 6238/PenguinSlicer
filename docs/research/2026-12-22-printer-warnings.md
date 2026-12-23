# Printer warnings that block a print

Written Tue 2026-12-22. All times are Pacific. It explains why a remote user could not print on
Tue 2026-12-22 when another person had passed the same warning on Fri 2026-12-18, and recommends
what PenguinSlicer should do.

**Marks.** *Seen*: in the owner's H2S's own messages or PenguinSlicer's lines, in the hosted log.
*Source*: read in the source or tables of Bambu Studio or OrcaSlicer. *Believed*: inferred, with
the reason given.

## Short answer

1. PenguinSlicer refused nothing. The file was sent, the print started, and 41 seconds later
   **the printer paused itself** and waited for an answer (seen).
2. The warning was `0500-8072`, "Live View camera is blocked". **The print of Fri 2026-12-18 met
   the same warning first**, and two more after it. Somebody answered each with the printer's
   command `ignore`, and the print ran to its end (seen).
3. The remote user was blocked because PenguinSlicer offers no way to give that answer. It
   offers only Stop print, and tells the user to go to the printer's screen.
4. Resuming does not pass this warning. On Fri 2026-12-18 `resume` was tried first, and the
   same warning came back one second later. Only `ignore` passed it (seen).
5. Bambu Studio and OrcaSlicer offer "Ignore this and Resume" for this code. PenguinSlicer
   should offer the same for a short list of codes, with the camera's picture beside the
   warnings that depend on what is on the bed.

## What happened

### Tue 2026-12-22: the remote user, one attempt

The log holds one send by this user that day, and no refused send.

| Time | The printer reported (seen) | PenguinSlicer (seen) |
|---|---|---|
| 06:46:03 | idle | Took the send; the connector fetched and uploaded the file |
| 06:46:15 | Accepted the start (`project_file`, `SUCCESS`), then `PREPARE` | `starting`, `preparing` |
| 06:46:23 | `RUNNING`; health report `0300-9600-0003-0001`, "The front door is open." | `preparing` |
| 06:46:56 | `PAUSE` while homing (stage 13), `print_error` 83918962 = `0500-8072`, "Live View camera is blocked"; health report `0500-0400-0002-0042`, "The Live View Camera is dirty or obstructed; please clean it and continue." | `waiting_for_person` one second later |
| 06:46:57 to 07:19:46 | No change for 33 minutes | The user's page kept asking for the status |
| 07:19:48 | Accepted `stop` (`SUCCESS`), then `FAILED`; `0300-400C`, "The task was canceled.", 3 s later | The user had pressed Stop print; the delivery job ended as stopped by the user |

**What the user was shown.** This comes from the code and the state above; the log keeps no
picture of the page. The print card's head read "Waiting for a person", with:

> The printer says: "Live View camera is blocked" (0500-8072)
>
> Fix the error showing on the printer's screen, then resume the print from the printer's
> screen. To stop the print instead, press Stop print.

**What they did next.** They stopped the print. The printer was then free, and a new send would
have been taken. They opened the page again at 09:09, 10:35 and 16:01, and opened the Send step's
help at 16:01, but sent nothing. The sliced file had expired at 09:28.

### Fri 2026-12-18: the earlier print, warnings passed

The connector was running and its messages were kept, so this account is from the printer itself.

| Time | The printer reported (seen) |
|---|---|
| 16:23:37 | A print starts, 290 layers |
| 16:24:19 | `PAUSE` while homing: **`0500-8072`**, with health report `0500-0400-0002-0042`: the same pair as Tue 2026-12-22 |
| 18:18:11 | Command `resume`, `SUCCESS`; `RUNNING` for one second, then `PAUSE` on `0500-8072` again |
| 18:18:17 | Command **`ignore`**, `SUCCESS`; `RUNNING` |
| 18:18:52 | `PAUSE`: **`0500-806E`**, "Foreign objects detected on heatbed; please check and clean up the heatbed." |
| 19:04:47 | `ignore`, `SUCCESS`; `RUNNING` |
| 19:06:03 | `PAUSE`: **`0500-8062`**, "The print plate marker was not detected. …" |
| 19:06:26 | `ignore`, `SUCCESS`; `RUNNING`, and no pause after it |
| 19:07:22 | Health report `0700-2300-0002-0025`, high feed resistance in AMS slot 4; the print went on |
| Sat 2026-12-19 00:03:28 | `FINISH`, layer 290 of 290, no error |

**Where the warnings were passed.** The account says Bambu Studio. The messages point to the
printer's own touchscreen (believed). The start and the `resume` and `ignore` commands carry
sequence ids in one run (14094 to 14115) and no `is_from_mqtt` mark, the form seen before for commands
given at the screen ([what the H2S sends](../orchestration/printer/h2s-messages.md)). The start
named a file already in the printer's storage. A command that did come over the network that evening, at 20:04, had
`is_from_mqtt` and sequence id 20003. The file may still have been sliced in Bambu Studio.

The owner said on Tue 2026-12-22 that they believe the person passed the warnings on the printer's own
screen, which agrees.

### The two days compared

- **Same first warning.** Tue 2026-12-22 never got past it, so the log cannot say whether
  `0500-806E` and `0500-8062` would have followed. They should be expected (believed).
- **One answer passes one check.** Each `ignore` cleared the warning standing at that moment. The
  next check then ran and could pause the print again.
- **Two earlier prints had no pause.** The hosted log goes back to Sun 2026-12-06 and holds four print
  starts. Those of Sun 2026-12-06 09:05 and Sun 2026-12-13 08:46 ran without one. Something changed at the
  printer between Sun 2026-12-13 and Fri 2026-12-18.

## Where a block can come from

**The printer** made this one. The relay reads `PAUSE` as waiting for a person
([`printer_reading.py:509`](../../delivery/relay/penguin_delivery_relay/printer_reading.py)),
the page gets the sentence at
[`errors.py:437`](../../delivery/relay/penguin_delivery_relay/errors.py), and the only action
offered is Stop print. Neither the relay nor the connector has a command to resume or ignore.

**PenguinSlicer** can refuse a send for the reasons below. None applied on Tue 2026-12-22. No
refusal looks at a warning: an idle printer is free whatever its screen shows
([`service.py:2019`](../../delivery/relay/penguin_delivery_relay/service.py)), and an open door
blocks nothing.

| Refusal at Send | Where (`delivery/relay/penguin_delivery_relay/`) |
|---|---|
| No printer; connector needs a restart; never reported; silent | `service.py:4969`, `4977`, `4983`, `4989` |
| No status yet; status too old; busy; **paused print**; unreachable; state not recognised | `relay.py:429`, `432`, `438`, `444`, `446`, `451` |
| Another print on its way | `service.py:4996`, `relay.py:455` |
| Model not sent to; sliced for another model; storage card missing or faulty | `model_families.py:259`, `295`, `303`, `304` |
| Nozzle differs | `plate_fit.py:101` |
| Filament source not nameable, gone or empty | `plate_fit.py:219`, `226`, `231`, `236`, `241` |

After the upload the connector looks again, and does not start the print if another is going or
the state is not recognised (`run_loop.py:2474` to `2503`), or if the printer is silent, an
earlier start is unsettled or the slot is empty (just before the start command, in the same file).

A print paused by a warning also stops everyone else: their sends are refused at `relay.py:444`
until somebody answers the warning or stops the print.

## Were the warnings real?

| Warning | What the evidence says |
|---|---|
| `0500-8072`, live view camera blocked | **Not stale:** the printer looked again on `resume` and raised it again within a second. **Harmless to the print of Fri 2026-12-18,** which finished. Whether the lens was dirty, covered or only badly lit is not known. |
| `0500-806E`, foreign objects on the bed | **Not known.** 46 minutes passed before the `ignore`, and somebody may have cleared the bed in that time. On Sat 2026-12-05 a camera warning did come with a part left on the bed, so this kind of warning can be true. |
| `0500-8062`, plate marker not detected | **Harmless that day:** passed after 23 seconds, and the print finished. |
| `0300-9600-0003-0001`, front door open | **Harmless here:** it also stood through the finished print of Sun 2026-12-13. |

Looking at the live view camera's lens, and at the picture it gives, would settle the first row.

## What Bambu Studio and OrcaSlicer do

Read at OrcaSlicer `v2.4.2` (8500fcdc) and Bambu Studio `master` (9d78c04e, Mon 2026-12-21).

**Which buttons.** Each model has a file of actions, `resources/hms/hms_action_093.json` for the
H2S, that lists button numbers for each `print_error` code. The two programs carry the same
entries for the codes below. The numbers are named in `DeviceErrorDialog.hpp`. 27 is "Ignore this
and Resume", 28 is "Problem Solved and Resume" and 5 is "Stop Printing".

| Code | Meaning | Buttons |
|---|---|---|
| `0500-8072`, `8084` | Live view camera blocked, dirty | 28, 27 |
| `0500-8085`, `8086` | Toolhead camera obstructed, dirty | 28, 27 |
| `0500-8092`, `0C00-8034` | Toolhead, live view camera failed to start; "This print can still continue" | 27, 5 |
| `0500-8061`, `8062` | No build plate detected, plate marker not detected | 27, 28 |
| `0500-808C` | Build plate offset | 27, 28 |
| `0500-8051` | Build plate is not the one in the file | 28, 27, 5 |
| `0500-806E` | Foreign objects on the bed | 21 only |

Neither program's list of buttons has a number 21, and a number it does not know is skipped, so
neither offers an answer to `0500-806E`. The printer still took `ignore` for it on Fri 2026-12-18.

**Which command.** "Ignore this and Resume" sends `ignore`; "Problem Solved and Resume" sends
`resume`. Both name the error (`command_hms_ignore`, `command_hms_resume`, `DeviceManager.cpp:1464`
and `1450` in OrcaSlicer, `1539` and `1525` in Bambu Studio):

```json
{"print": {"command": "ignore", "err": "83918962", "param": "reserve",
           "job_id": "0", "sequence_id": "<n>"}}
```

`err` is `print_error` in decimal, and `job_id` is the report's own, `"0"` on this printer.

**Still believed:** that the H2S takes `ignore` from the network. It has been seen only in the
form given at the screen. The H2S does take `stop` from the network in the same programs' form,
and its report says commands need no signing.

## What PenguinSlicer should do

**Let a user answer the warning from the page.** While a print waits on a listed code, the print
card shows the printer's sentence and up to three buttons:

- **Try again**: sends `resume`. The printer makes the check again.
- **Ignore and continue**: sends `ignore`, after a question that says what is being passed.
- **Stop print**, as now.

If another check pauses the print, the card shows the new warning as a new question. One press
never answers two warnings. If the same warning returns after Try again, the card says so.

**A list of what may be passed.** A code not on the list keeps today's behaviour.

| Set | Codes | What can go wrong if the warning is true |
|---|---|---|
| **Camera** | `0500-8072`, `8084`, `8085`, `8086`, `8092`, `0C00-8034` | The printer's camera checks may miss a problem. `0500-8086` once stood while a part was on the bed. |
| **Bed** | `0500-8061`, `8062`, `808C`, `8051`, `806E` | The printer prints with no build plate, on a badly placed or wrong one, or into an object. The printer can be damaged. |
| **Never** | Everything else, among them temperature, motor, fan, filament, nozzle, fire and laser faults, and the detection of a failing print (`0300-8003`) | Needs a person at the printer. |

**What a remote user needs to see:** the printer's sentence and code, what ignoring it risks in one
sentence, and a picture of the bed taken after the pause, with its time. For a live view camera
warning the picture is also the test of the warning: a clear picture means the camera is not
blocked. If the picture is dark or blocked, it cannot support ignoring a Bed warning.

**Changes needed:**

- **The relay:** the list of codes, as a table beside the fault tables, each row marked seen or
  believed; an answer from the page, kept and given to the connector as a print stop is; and its
  outcome: went on, the same warning again, another warning, refused, or no answer from the printer.
- **The connector:** a new ability. It sends an answer once, and only when a whole, fresh report
  shows the same print paused on the same warning. The report's `err` helps here. It carries a number before
  the code that differed at every pause (`405008072`, `505008072`, `80500806E`), so an answer meant
  for one pause cannot reach the next (the reading is believed). It is not among the keys kept when
  a long report is cut (`printer_report.py`, `KEEP`) and must be added.
- **The contracts:** the ability and the answer in
  [the connector and the relay](../../contracts/connector-relay.md), the page's request and the
  printer object's buttons in [the wizard and the front server](../../contracts/wizard-front-server.md).
  An older connector lists no such ability, and the page then shows today's text.
- **The Rust connector** must carry this ability too, or the buttons disappear for those who move to it.
- **The simulated printer:** a scenario cut from Fri 2026-12-18, with all three warnings, the
  failed `resume` and the three `ignore` commands.

**A small defect with a small fix.** For these codes the page says "Fix the error showing on the
printer's screen, then resume the print". On Fri 2026-12-18 that did not work until the warning
was ignored. The sentence should also say, for the listed codes only, that the warning can be ignored
on the printer's screen. This is a second sentence in `errors.py` chosen by code, the
documentation page that quotes it, and their tests. It helps the person at the printer whether or not the
buttons are built.

## Choices for the owner

### 1. Which warnings may a user pass from PenguinSlicer?

| Option | What the user sees | Cost |
|---|---|---|
| A. Camera set only | Buttons on camera warnings. Bed warnings still need a person at the printer. | Safest, needs no picture. On Fri 2026-12-18 it would have passed the first pause and stopped at the second. |
| B. Camera set at once; Bed set only with a fresh picture | As A until the camera's picture is in PenguinSlicer. Then a Bed warning shows the picture, and the button works after the user confirms the bed is clear and the build plate is in place. | Depends on the camera project. A user can still misjudge a picture. |
| C. Both sets, without a picture | Buttons on every listed warning | Would have let the print run. A remote user would be guessing about the bed. |

**Recommendation: B.** It goes further than Bambu Studio on one code, `0500-806E`, which that
program does not let a user pass. Leaving that code out is a variation of B, and a remote user
could then be stopped there.

### 2. Who may answer a warning?

| Option | What the user sees | Cost |
|---|---|---|
| A. Anyone in the Onshape group | The buttons are on everyone's page, as Stop print is | Somebody may pass a warning on another person's print |
| B. Only the person who sent the print | Others see the warning and Stop print | A paused print holds the printer until the sender returns |

**Recommendation: A**, with the name of the person who answered shown on the card and kept in the log.

## What is not known, and what would close it

| Gap | What closes it |
|---|---|
| Whether the H2S takes `ignore` and `resume` from the network | One calibration run with a person at the H2S: cover the live view camera, start a small print, send each command and read the answer. **It should come before the buttons are built**, since they depend on it. |
| Why the live view camera reads as blocked | Look at the lens and the live picture. The two paused prints began at 16:23 and 06:46, the two others at 09:05 and 08:46, so low light is possible, but four prints prove nothing. |
| Whether something was on the bed on Fri 2026-12-18 at 18:18 | Ask the person who printed |
| Every other listed code, and every other model | Believed from the tables until seen in the log |

The log also settles a point that was believed: a stop from PenguinSlicer works while the H2S waits
for a person (seen Tue 2026-12-22 07:19:48). It belongs in
[what the H2S sends](../orchestration/printer/h2s-messages.md) when this work is built, with
`ignore` and the `err` field.
