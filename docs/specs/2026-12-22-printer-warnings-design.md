# Answering a printer's warning from PenguinSlicer: design

Written Tue 2026-12-22. The evidence is in
[Printer warnings that block a print](../research/2026-12-22-printer-warnings.md).

**Terms.** A **pause warning** is a warning on [the two lists](#which-warnings) that a paused print
waits on. A **warning answer** is one user's answer to one pause warning: **Try again** or
**Ignore and continue**. A **camera picture** is as in the camera's design.

## Short answer

When the printer pauses a print on a warning such as "Live View camera is blocked", any user of the
printer's Onshape group can answer it from the print card, without going to the printer.

- **Camera warnings** can be answered at once.
- **Bed warnings** can be answered only after the user has looked at a camera picture taken after the
  pause, and has confirmed what it shows. The server enforces this, not only the page.
- **Every other warning** needs a person at the printer.
- One press answers one warning. If the printer stops on another check, that is a new question.
- **Not yet seen:** that the H2S takes these answers from the network. If it does not, the user is
  sent to the printer's screen.

## What a user sees

The print card shows the printer's sentence and code, then:

| | Camera warning | Bed warning |
|---|---|---|
| **Try again** | Sent at once. The printer makes its check again | After a picture and the confirmation |
| **Ignore and continue** | After a question that names the risk | After a picture and the confirmation |
| **Stop print** | As for any print | As for any print |

**Try again** needs the picture on a Bed warning too. The H2S was seen to repeat its check for a camera
warning. For a Bed warning nobody has seen what it does, and it may simply print.

While an answer is on its way, both buttons are off and the card names who pressed. Then one of these:

| What happens | What the card shows |
|---|---|
| The print goes on | The print, as before |
| The printer shows the same warning again | The buttons, and that the same warning came back |
| The printer shows another warning | That warning, as a new question |
| The printer refuses | "The printer did not accept the answer." and to answer on the printer's screen. No buttons |
| Nothing changes in 30 seconds | "The printer did not act on the answer." and the same. No buttons |
| The answer never reached the printer in a minute | "The answer did not reach the printer." and the buttons |

When no camera picture can be taken, a Bed warning has no answer buttons, and the card says why and
sends the user to the printer. An older printer connector gives neither set buttons.

For every pause warning the sentence about the printer's screen also says that the warning can be
ignored there.

## Which warnings

| Set | Codes | The risk the question names |
|---|---|---|
| **Camera** | `0500-8072`, `0500-8084`, `0500-8085`, `0500-8086`, `0500-8092`, `0C00-8034` | The printer's camera checks may miss a problem |
| **Bed** | `0500-8061`, `0500-8062`, `0500-808C`, `0500-8051`, `0500-806E` | An object on the build plate, or a plate that is missing, wrong or out of place, can damage the printer |

`0500-8072`, `0500-806E` and `0500-8062` were seen passed by `ignore` at the H2S's screen on
Fri 2026-12-18. The other rows are believed, from Bambu Studio's and OrcaSlicer's tables. The list is
the relay's, so changing it needs no new printer connector.

## Rules

1. **One answer, one pause.** An answer names the printer connector's watch of the print, the warning's
   code and the mark the printer gives each pause (the report's `err`, which differed at every pause
   seen). A report without that mark offers no buttons.
2. **The printer connector looks again before it sends.** It sends only while a whole, fresh report
   shows that same pause under that same watch, and never under a watch in which it sent a stop.
3. **Never twice.** The printer connector takes an answer once. A restarted one has a new watch, so an
   older answer never matches. The message is sent so that the network library cannot repeat it later
   (MQTT QoS 0, as the start is sent). Once an answer has gone to the printer, that pause takes no other
   from PenguinSlicer.
4. **The server checks the picture** (Bed set). It must be a picture of this printer, asked for after
   the relay first heard of this pause, at most two minutes ago (*proposed*), and given to the
   same user who answers. The request must also say that the user confirmed the build plate.
5. **A stop wins.** While a print stop is on its way no answer is taken or given.
6. **Who.** Any user of the group. The name is shown on the card and kept in the log.

## When things cross

| What happens | Result |
|---|---|
| The page's request is lost | Nothing was asked. The page says so and the buttons stay |
| Two users press at once, or one presses twice | The first is kept. The second is shown the first, with its name, and nothing more is sent |
| The warning clears or changes before the answer arrives | Relay: "The printer is no longer waiting on this warning." Printer connector: it holds the answer, and the relay drops it at the next sync |
| Somebody answers at the printer first | The same |
| The same warning returns before the answer arrives | It is another pause with another mark, so the answer is not sent |
| The sync that carries the answer is lost | The relay gives it again at the next sync, until a minute after the press |
| The sync that says it was sent is lost | The printer connector says it again. It does not send again |
| The printer connector restarts before sending | New watch: the answer is never sent, and the relay drops it |
| The printer connector restarts after sending | The same. What the printer does next is shown as it is |
| The front server restarts | The answer is in the printer's record and goes on. For a Bed warning not yet answered, the user takes a new picture |
| Stop print and an answer together | Asked before the answer is sent: only the stop goes. After: both reach the printer in that order |
| The print ends | The answer is dropped |

## The message to the printer

As Bambu Studio and OrcaSlicer send it (believed to be taken from the network; seen only from the screen):

```json
{"print": {"command": "ignore", "err": "83918962", "param": "reserve",
           "job_id": "0", "sequence_id": "<n>"}}
```

Try again is the same with `resume`. `err` here is the report's `print_error` in decimal, and `job_id` the
report's own. The printer's answer is kept whole in the log, with what the printer did next, so
the first real use settles whether this works.

A print whose report says it is not a plain print (Bambu's programs refuse these commands for a laser
job, `job_attr` bits 4 to 7 above 1) offers no buttons.

## The camera's place

The relay asks the camera two things, through one small interface:

- can a camera picture be taken of this printer now?
- when was this picture asked for, if it is of this printer and this user has been given it?

The wizard asks its camera part for one thing: take a picture of this printer, show it, and say its id.

Until the camera's work is joined, the first answer is always no.

## What changes elsewhere

- [The connector and the relay](../../contracts/connector-relay.md): the ability `warning_answers`; the sync answer's
  `warning_answers`; a printer entry's `warning_answers_sent` and `warning_answer_replies`; `err` and
  `job_attr` in the keep list.
- [The wizard and the front server](../../contracts/wizard-front-server.md): `current.pause_warning` and
  `POST /api/printer/warning-answer`.
- [The relay and its caller](../../contracts/relay-caller.md): `answer_warning` and the printer record's `warning_answer`.
- **The camera's design** lacks three things this needs: the relay must keep, for two minutes after a picture is
  asked for, when it was asked and which users were given it; the page must have the picture's id to send
  back; and asking must be refused to nobody because the print is paused.
- **The Rust printer connector** needs the same ability. Without it the buttons are not shown.
