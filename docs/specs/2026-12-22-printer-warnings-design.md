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
- **Only on the H2S** for now, the one model whose pauses were seen. Other models show today's text.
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
| The answer did not go: the printer connector held it, or a minute passed | "The answer did not reach the printer." and the buttons |
| An earlier answer to this pause went, or may have gone, or the printer was sent a stop | "This warning can no longer be answered from PenguinSlicer." and to answer on the printer's screen. No buttons |

When no camera picture can be taken, a Bed warning has no answer buttons, and the card says why and
sends the user to the printer. The same holds when the printer does not report whether its light is on, since
the picture may be dark. When a picture was asked for and failed (the camera turned off since, or its
video of a kind PenguinSlicer cannot show), or may be dark, the buttons stay off, and the card says why
and sends the user to the printer in the same way. The user may take another. An older printer connector gives neither set buttons.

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
4. **The server checks the picture** (Bed set), at the moment and on the reading with which it writes the answer. It must be a picture of this printer, asked for after
   the relay first heard of this pause, at most two minutes ago (*proposed*), and given to the
   same user who answers. A picture for which the printer's light could not be turned on, or was not known, does not count. The request must also say that the user confirmed the build plate.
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
| The front server restarts | The answer is in the printer's record and goes on. For a Bed warning not yet answered, the user takes a new picture |
| The server's time of day is set back after the pause | No picture counts until the clock has passed the moment of the pause. The card asks for a new picture again; the printer's screen always works |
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

**What remains possible.** A message sent on a report up to 3 seconds old, or held up by a stalled network
connection, can arrive after somebody answered at the printer's screen and the printer paused on something
else. Whether the printer refuses a message whose `err` names another warning is not known; the session at the
H2S settles it.

A print whose report says it is not a plain print (Bambu's programs refuse these commands for a laser
job, `job_attr` bits 4 to 7 above 1) offers no buttons.

## The camera's place

[The camera](2026-12-22-printer-camera-design.md) takes the picture. The relay asks it two things:

- can a camera picture be taken of this printer now?
- if this picture is of this printer and this user has been given it: when was it first asked for, and
  may it be dark?

The camera remembers a picture for ten minutes. The two minutes of rule 4 are counted here, from the
moment the picture was first asked for. Users who ask at the same time share one picture, so a user who
joins after the pause a picture asked for before it must take another.

The wizard asks the camera for one thing: take a picture of this printer, and give it with its id, when it
was taken, and whether the light was on. It gives an id only once the browser has decoded the picture. The
card puts the picture and the buttons it turns on on the page in one step, and turns the buttons off if the
picture goes.

**A picture that shows nothing counts today.** Only a light that is off, or not reported, makes a picture dark.
The H2S's pictures of Wed 2026-12-23 were almost black with the lights reported on, and such a picture turns
the buttons on. What to do about it is
[an open choice in the camera's design](2026-12-22-printer-camera-design.md#an-open-choice-a-picture-that-shows-nothing).

**What the server's check proves, and what it does not.** It proves that the server gave this user this
picture. It cannot see that the picture was on the screen or that anybody looked: the page sees to the first,
and the user's confirmation stands for the second. A signed-in user's own program could fetch a picture and
answer without showing it. The rule guards against a careless press, not against somebody who means to pass
over a warning.

## What changes elsewhere

- [The connector and the relay](../../contracts/connector-relay.md): the ability `warning_answers`; the sync answer's
  `warning_answers`; a printer entry's `warning_answers_sent` and `warning_answer_replies`; `err` and
  `job_attr` in the keep list.
- [The wizard and the front server](../../contracts/wizard-front-server.md): `current.pause_warning` and
  `POST /api/printer/warning-answer`.
- [The relay and its caller](../../contracts/relay-caller.md): `answer_warning` and the printer record's `warning_answer`.
- [The camera's design](2026-12-22-printer-camera-design.md#the-work-on-warnings): the relay also
  remembers whether a picture may be dark.
- **The Rust printer connector** needs the same ability. Without it the buttons are not shown.
