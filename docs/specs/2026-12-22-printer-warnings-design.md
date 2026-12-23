# Answering a printer's warning from PenguinSlicer: design

Written Tue 2026-12-22. The evidence is in
[Printer warnings that block a print](../research/2026-12-22-printer-warnings.md).

**Terms.** A **pause warning** is a warning on [the lists](#which-warnings) that a paused print
waits on. A **warning answer** is one user's answer to one pause warning: **Try again** or
**Ignore and continue**. A **camera picture** is as in the camera's design.

## Short answer

When the printer pauses a print on a warning such as "Live View camera is blocked", any user of the
printer's Onshape group can answer it from the print card, without going to the printer.

- **Camera warnings** can be answered at once.
- **Bed warnings** can be answered after a question that asks whether the build plate is in place and
  clear. The card offers a camera picture to help with that, and never requires one.
- **The printer's own warning that a print seems to be failing** can be answered after a question that names
  the risk. It has one answer, **Ignore and continue**.
- **Every other warning** needs a person at the printer.
- **Only on the H2S** for now, the one model whose pauses were seen. Other models show today's text.
- One press answers one warning. If the printer stops on another check, that is a new question.
- **Not yet seen:** that the H2S takes these answers from the network. If it does not, the user is
  sent to the printer's screen.

## What a user sees

The print card shows the printer's sentence and code, then:

| | Camera warning | Bed warning | Failing print warning |
|---|---|---|---|
| **Try again** | Sent at once. The printer makes its check again | After the question | Not offered |
| **Ignore and continue** | After a question that names the risk | After the question | After a question that names the risk |
| **Take a picture** | When PenguinSlicer can read the printer's camera | The same | The same |
| **Stop print** | As for any print | As for any print | As for any print |

The question at a Bed warning: "Is the build plate in place and clear?", then the risk. **Try again** asks it too, and adds that the
printer may start printing. The H2S was seen to repeat its check for a camera
warning. For a Bed warning nobody has seen what it does, and it may simply print.

The question at a Failing print warning: "Ignore this warning and go on with the print? If the print is failing,
going on wastes filament, and loose plastic can damage the printer." There is no **Try again**, because going on
is all that Bambu's programs offer for it: the printer has no check to make again first. If it pauses the print again
later, that is a new question. No such pause was seen, so what the printer does is believed.

While an answer is on its way, both buttons are off and the card names who pressed. Then one of these:

| What happens | What the card shows |
|---|---|
| The print goes on | The print, as before |
| The printer shows the same warning again | The buttons, and that the same warning came back |
| The printer shows another warning | That warning, as a new question |
| The printer refuses | "The printer did not accept the answer." and to answer on the printer's screen. No buttons |
| Nothing changes in 30 seconds | "The printer did not act on the answer." and the same. No buttons |
| The answer did not go: the printer connector held it, or a minute passed | "The answer did not reach the printer." and the buttons |
| An earlier answer to this pause went, or may have gone, or the printer was sent a stop | "This warning can no longer be answered from PenguinSlicer." and to answer on the printer's screen. No buttons |

The camera picture stands on the card above the buttons, with its time and, when the printer's light was off,
that it may be dark. One that failed says so. A pause that cannot be answered here, and a print that failed, have
**Take a picture** too ([the camera's design](2026-12-22-printer-camera-design.md#on-the-print-card)).
An older printer connector gives no set buttons.

For a Camera or Bed warning the sentence about the printer's screen also says that the warning can be
ignored there.

## Which warnings

| Set | Codes | The risk the question names |
|---|---|---|
| **Camera** | `0500-8072`, `0500-8084`, `0500-8085`, `0500-8086`, `0500-8092`, `0C00-8034` | The printer's camera checks may miss a problem |
| **Bed** | `0500-8061`, `0500-8062`, `0500-808C`, `0500-8051`, `0500-806E` | An object on the build plate, or a plate that is missing, wrong or out of place, can damage the printer |
| **Failing print** | `0300-8003` | Going on wastes filament, and loose plastic can damage the printer |

`0500-8072`, `0500-806E` and `0500-8062` were seen passed by `ignore` at the H2S's screen on
Fri 2026-12-18. The others are believed, from Bambu Studio's and OrcaSlicer's tables. The list is
the relay's, so changing it needs no new printer connector.

**Near this kind, and left for a person at the printer:** filament piled up in the waste chute, a clogged or covered
nozzle, filament that does not come out, and a skipped motor step. Each can harm the printer or needs a hand on it.
[The details](../../delivery/README-details.md#the-warning-answer) name their codes.

**Which models.** The rules below rest on the mark the printer gives each pause. A model is added when the
log holds, from a printer of that model: whole status reports, at least two pauses of one print with
another mark at each, and `ignore` taken. Today that is the H2S. A printer that reports only what changed
could show a new warning under the last one's mark for one message.

## Rules

1. **One answer, one pause.** An answer names the printer connector's watch of the print, the warning's
   code and the mark the printer gives each pause (the report's `err`, which differed at every pause
   seen). A report without that mark offers no buttons.
2. **The printer connector looks again before it sends.** It sends only while a whole report less than 3
   seconds old shows that same pause under that same watch, and never under a watch in which it sent a
   stop. With an older report it asks the printer for a new one and waits up to 5 seconds. An answer
   it cannot send then is over: it never goes later, and the card says so.
3. **One pause, one message.** The printer connector remembers the pause it sent an answer for until a
   report shows the printer out of it, whatever is pressed next. The message is sent so that the network
   library cannot repeat it later (MQTT QoS 0, as the start is sent). The server remembers that it handed an
   answer out, so a restarted printer connector is given no other for that pause, sent or not.
4. **PenguinSlicer does not put its own judgement in place of the user's.** A picture is an aid. The code never judges
   whether one is good enough, and no picture, an old one, a dark one, a failed one or somebody else's
   changes no button, no question and no word about answering. The server asks nothing about it. The person who
   answers may have it from somebody at the printer, or be there. What they answer for is the question.
5. **A stop wins.** While a print stop is on its way no answer is taken or given.
6. **Who.** Any user of the group. The name is shown on the card and kept in the log.

## When things cross

| What happens | Result |
|---|---|
| The page's request is lost | Nothing was asked. The page says so and the buttons stay |
| Two users press at once, or one presses twice | The first is kept. The second is shown the first, with its name, and nothing more is sent |
| The warning clears or changes before the answer arrives | Relay: "The printer is no longer waiting on this warning." Printer connector: it holds the answer and says so, and the relay ends it |
| Somebody answers at the printer first | The same |
| The same warning returns before the answer arrives | It is another pause with another mark, so the answer is not sent |
| The sync that carries the answer is lost | The relay gives it again at the next sync, until a minute after the press |
| The sync that says it was sent is lost | The printer connector says it again. It does not send again |
| The printer connector restarts before it is given the answer | New watch: the answer is never sent, and the buttons come back |
| The printer connector restarts after it was given the answer, sent or not | The pause takes no other answer from PenguinSlicer. What the printer does next is shown as it is |
| The printer connector loses its watch for a moment | The same as a restart, and the printer connector still remembers the pause |
| The answer lapses just as the printer connector sends it, and the user presses again | The second is not sent. The card sends the user to the printer's screen |
| The printer's reports stall | No answer goes. The card says that it did not reach the printer |
| The front server restarts | The answer is in the printer's record and goes on. |
| Stop print and an answer together | Asked before the answer is sent: only the stop goes. After: both reach the printer in that order |
| The print ends | The answer is dropped |

## The message to the printer

As Bambu Studio and OrcaSlicer send it (believed to be taken from the network; seen only from the screen):

```json
{"print": {"command": "ignore", "err": "83918962", "param": "reserve",
           "job_id": "0", "sequence_id": "<n>"}}
```

Try again is the same with `resume`, and so is Ignore and continue on a Failing print warning: it is what Bambu's
programs send for their button "Resume (defects acceptable)". `err` here is the report's `print_error` in decimal, and `job_id` the
report's own. The printer's answer is kept whole in the log, with what the printer did next, so
the first real use settles whether this works.

**What remains possible.** A message sent on a report up to 3 seconds old, or held up by a stalled network
connection, can arrive after somebody answered at the printer's screen and the printer paused on something
else. Whether the printer refuses a message whose `err` names another warning is not known; the session at the
H2S settles it.

A print whose report says it is not a plain print (Bambu's programs refuse these commands for a laser
job, `job_attr` bits 4 to 7 above 1) offers no buttons.

## The camera's place

[The camera](2026-12-22-printer-camera-design.md) takes the picture. The wizard asks it for one thing: take a picture of this
printer, and give it with when it was taken and whether the light was on. The picture shown is of this print and says
when it was taken; it stays through the next pause.

## What changes elsewhere

- [The connector and the relay](../../contracts/connector-relay.md): the ability `warning_answers`; the sync answer's
  `warning_answers`; a printer entry's `warning_answers_sent` and `warning_answer_replies`; `err` and
  `job_attr` in the keep list.
- [The wizard and the front server](../../contracts/wizard-front-server.md): `current.pause_warning` and
  `POST /api/printer/warning-answer`.
- [The relay and its caller](../../contracts/relay-caller.md): `answer_warning` and the printer record's `warning_answer`.
- **The Rust printer connector** needs the same ability. Without it the buttons are not shown.
