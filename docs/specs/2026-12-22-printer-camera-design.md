# The printer's camera: design

**Tue 2026-12-22, with the owner's choices of Wed 2026-12-23.** Built:
[the debug mode](#the-debug-mode), the scripts for [the calibration run](#the-calibration-run) and, on
Wed 2026-12-23, the camera picture itself, against the simulated printer. The calibration run of the
same day read pictures from the owner's H2S this way. **They were almost black, so no picture has yet
shown the build plate** ([what it found](#what-the-calibration-run-found)). What the H2S has not shown is
marked believed and kept in few places.

**Terms.** A **camera picture** is one still picture from the printer's camera. A **picture
request** is one user asking for one. **LAN Only Liveview** is the setting on the printer's
touchscreen that lets programs on its network see the camera. The
**debug mode** is a temporary way to run **test scripts** at one printer connector. The **printer connector** and the
**relay** are as in [the architecture](../architecture.md#printers).

## Short answer

A user presses **Show the camera** and sees one camera picture, taken at that moment, with its
time. If the printer's light is off, it is turned on for the picture and off again afterwards. The
picture is meant to be enough to judge whether the plate is clear and whether a warning can be passed
over; no picture from a real printer has shown that yet.

- **The H2S allows it now.** It serves its camera on the local network by a standard protocol,
  with the access code the printer connector already holds. The owner's H2S
  reported LAN Only Liveview on, with the camera's address, in every status message kept from
  Sat 2026-12-19 to Tue 2026-12-22.
- **No video program is needed.** The printer connector takes one complete picture out of the
  camera's video and passes it on as it is. The user's browser, which can already show such
  video, turns it into a picture.
- **It is a small addition to either printer connector,** Python or Rust, and costs almost
  nothing to run: 1,000 pictures cost about 1 cent to send.
- **Reading the camera works at the real H2S:** a complete picture came every time, within a second and
  a half, and the wizard's own decoder shows it.
- **What is left is what the picture shows.** Those of Wed 2026-12-23 were almost black with the lights
  reported on. What the page should do with such a picture is
  [an open choice](#an-open-choice-a-picture-that-shows-nothing).

## What a user sees

**Show the camera** is in three places: the printer details, the Send step while the printer is
free, and beside a printer's warning, where
[the work on warnings](#the-work-on-warnings) places it.

Pressing it shows "Taking a picture…", then the camera picture with "Taken at 4:12:07 pm" and a
button **Take a new picture**. A picture more than a minute old says how old it is. Nothing is
fetched until someone presses, and the picture goes when the user closes it.

Under the picture: "Look at the whole picture. Thin or clear plastic may not show."

When the light was off and could not be turned on, the page adds: "The printer's light is off, so
the picture may be dark."

| When there is no picture | What the page says |
|---|---|
| LAN Only Liveview is off | "Shop H2S is not sharing its camera. On the printer's touchscreen, turn on LAN Only Liveview." |
| The printer connector is of an earlier version | "The printer connector Shop needs a restart before it can take pictures. Restart it on its computer, then try again." |
| The picture did not arrive | "The printer connector could not get a picture from Shop H2S. Try again in a moment." and **Try again** |
| The browser cannot show it | "This browser cannot show the picture. Try Chrome." |

Every printer whose camera PenguinSlicer can read has the button, with nothing to turn on in
PenguinSlicer. A model whose camera it cannot read shows none. A failed picture never blocks a
print: Send works as it does without the camera.

**What a camera picture can and cannot settle.** It should show a finished part left on the plate, a
large loose object, or a print that has come loose. It cannot show whether the plate is clean,
whether a thin line of plastic is left, or anything outside the camera's view. How much of the
H2S's plate is in view while the printer is idle is not known.

## How a picture reaches the user

```mermaid
sequenceDiagram
    participant U as User's browser
    participant R as Relay
    participant C as Printer connector
    participant P as Printer
    U->>R: Show the camera
    C->>R: Sync (already waiting)
    R-->>C: Picture request
    C->>P: Open the camera, log in
    P-->>C: Video
    Note over C: Keeps the first complete picture,<br/>closes the camera
    C->>R: The picture
    R-->>U: The picture
    Note over U: Turns it into an image
```

- **The printer connector only calls out,** as today. While the printer is idle its sync is
  already waiting at the relay, so a picture request reaches it at once. During a print it syncs
  every 10 seconds, so a picture may take up to 10 seconds longer.
- **The camera is open only while a picture is taken.** The connector gives up after 15 seconds.
  Taking a picture never delays a sync, a print or a stop.
- **One picture at a time for each printer.** Two users who ask together get the same picture.
  Bambu Lab's cameras are reported to cope badly with several viewers at once.
- **The browser does the conversion.** So neither the printer connector nor the server carries
  video software, and the server, which holds PenguinSlicer's credentials, never opens video
  sent from outside.
- **A deploy loses at most a request.** Picture requests are kept only in the relay's memory. When
  a request is lost, the page asks again by itself, once.

## The light

A picture taken in the dark is useless, so the printer connector lights the plate for it.

- **Off before the picture:** the printer connector turns on each chamber light the printer reports as
  off, waits until the printer reports it on, takes the picture, and turns those same lights
  off again.
- **On already:** it is left alone. A light whose state the printer does not report is left alone too.
- **It cannot be switched:** the picture is taken anyway, and the page says that it may be dark.
- **Two requests at once** share one picture and one switching of the light. A request that comes
  while the light is being put back waits until the printer reports it off, so that the light
  the printer connector turned on is never taken for one that was on before.
- **The connection to the printer is lost in the middle:** the lights to put back are kept, and put
  back when the printer answers again.
- **A light is put back within five minutes or not at all.** By then somebody may have turned it on for
  themselves, so the printer connector leaves it as it is and says so once in its log file. It also stops
  after eight tries at a printer that never reports the light off.
- **The printer connector is stopped in the middle:** it puts the light back before it ends, also while it
  still waits for the camera to answer. If it is
  killed or its computer loses power, a note beside its settings, written before the light was
  switched, lets a start within those five minutes put the light back.

What remains possible: a printer connector killed, or a connection lost, for longer than five minutes
leaves the light on. A person
who turns the light on at the printer in the seconds of the picture sees it go off again.

The light's command is the one new thing the printer connector sends the printer. The H2S took it for both
chamber lights on Wed 2026-12-23, and its report said so 1.4 seconds after they were told to go off, and 2.4
seconds after they were told to go on.

## Who may see it, and what is kept

A camera in a workshop or a home may show people.

- **Who:** signed-in users of the printer's Onshape group, the same people who may send to the
  printer and stop its prints. There are no permissions within a group.
- **Somebody removed from the Onshape company** keeps the camera while their sign-in lasts, as they keep
  the group's configuration and its printers: until thirty days pass without use, and each use starts the
  thirty days again. [The open choice](#an-open-choice-somebody-removed-from-the-onshape-company) below is
  whether that is right for a camera.
- **Always available:** there is no switch in PenguinSlicer. Every user of the group can ask for a
  picture whenever the printer shares its camera.
- **The person at the printer has the last word.** With LAN Only Liveview off on the
  touchscreen, no picture can be taken.
- **Kept:** no camera picture is stored. The relay holds one in memory until it is fetched, at most
  two minutes. No picture goes to the log, Sentry or the state bucket.
- **Recorded:** each picture request writes a log line: who asked, for which printer, how long it took,
  the picture's size and format, or why it failed.
- **The access code** goes only to the printer connector's own address for the printer, never
  to an address read from a message, and only after the camera's certificate names the right
  serial number.

## An open choice: somebody removed from the Onshape company

**What happens as built.** PenguinSlicer reads which groups a user is in when they sign in, and keeps the
list in their sign-in. It reads it again only inside Onshape's panel, when Onshape names a company the list
lacks. A sign-in lasts thirty days from its last use. So a person who leaves the Onshape company, and
goes on opening PenguinSlicer outside Onshape, can go on using that group's configuration, send to its
printers and stop their prints. That was accepted
([the architecture](../architecture.md#security)) until the Onshape app is public; from then on groups are read every day. The camera adds a view into the room.

**Why it is not simply read more often.** Until the app is public each reading spends one of the 2,500 calls
a year that Onshape allows the app
([the allowance](../../front/README.md#onshapes-yearly-allowance-of-calls)).

| Option | What it costs | What a user sees |
|---|---|---|
| **A. As built,** until the daily reading begins with the public app | Nothing | No difference. A removed person can take pictures for as long as they keep using PenguinSlicer |
| **B. Read the groups again before a picture when the last reading is over a day old** | At most one call for each user on each day they use the camera: ten people who use it on 100 days a year spend up to 1,000 of the 2,500. Some work: the sign-in has to keep the time of the last reading | The first picture of a day takes a little longer. While Onshape does not answer, there is no picture. A removed person loses the group, its printers included, within a day of their next use of the camera |
| **C. The same, when the last reading is over a week old** | The same work, and at most 52 calls a year for each user: 520 for ten people | As B, but a removed person may keep the camera for a week |

Under each of them, turning LAN Only Liveview off on the printer's touchscreen ends all pictures at once, for
everybody.

**Recommendation: A.** The same person can already start and stop prints on that printer, which B
and C would end only for somebody who uses the camera; and the daily reading closes all of it, at no cost, when the app is public.
If a printer stands in a home, or people often leave the group, C buys most of the protection for about half of B's calls.

**Not known:** when the app becomes public, how often people leave the groups that use PenguinSlicer, and
how often they will use the camera.

## An open choice: a picture that shows nothing

**What happens as built.** The page counts a picture as dark only when the printer reports its light off or
does not report it. A picture taken with the light reported on and almost black, like all of those of Wed
2026-12-23, is shown like any other:

- **Show the camera** shows the black picture, its time and "Look at the whole picture. Thin or clear plastic may
  not show." Nothing says that the picture shows nothing.
- **At a warning about the build plate** the black picture turns on **Try again** and **Ignore and continue**.
  The question that follows asks whether the user looked at the picture, and whether the build plate is in place and
  clear. Somebody who presses through it passes the warning without having seen the build plate. The server
  accepts it: the picture is fresh, their own, and not dark by the light. **What stops them is only that
  they see the black picture and answer the question honestly.**
- **At a warning about a camera** no picture is needed, so nothing changes.

**The figures.** Brightness from 0 to 255, worked out by the wizard's decoder in Chromium:

| Picture | Average | Spread | 99 of 100 points are darker than |
|---|---|---|---|
| H2S, lights reported on (14 pictures) | 30 | 7 | 55 |
| H2S, lights off (1 picture) | 27 | 4 | 38 |
| The simulated printer's drawn plate | 68 | 37 | 236 |

| Option | What it costs | What a user sees |
|---|---|---|
| **A. As built** | Nothing | A black picture, with the buttons on |
| **B. The page says so.** It measures the picture it has just decoded and, when almost nothing can be made out in it, says that it shows almost nothing | A small change in the page | A line under the picture. The buttons of a warning about the build plate still turn on |
| **C. The page says so, and the picture does not count** for a warning about the build plate, as a picture with the light off does not today | As B, and a little more in the print card. No change at the server or the printer connector | The line, **Take a new picture**, and to check the build plate and answer on the printer's screen. A picture that is dark but usable may be turned down too, and the user then goes to the printer |
| **D. No answer to a warning about the build plate from PenguinSlicer** until a real picture has shown the plate | A small change in the relay's list | Those warnings are answered at the printer, as before. Warnings about a camera are not affected |

The server cannot do the measuring in C: it never decodes a picture. As with the look itself, the rule guards against a
careless press, not against somebody who means to pass over a warning. None of B and C finds a
picture that is bright and blurred, or one that shows the wrong part of the printer.

**Recommendation: C, and D until C is built.** The button rests on the picture, so a picture that shows nothing
must not turn it on. A first limit could be: 99 of 100 points darker than 80, and a spread under 12. It turns
down all fifteen of the H2S's pictures and keeps the drawn one. It should be set again once a picture shows the
build plate.

**Not known:**

- **Why the pictures are black.** They stayed the same for the nine seconds of the longest look, so waiting
  longer does not help. Switching the lights changed them by only 3 of 255. The H2S itself paused a
  print on Fri 2026-12-18 and again on Tue 2026-12-22 with "Live View camera is blocked" (0500-8072) and
  reported the camera "dirty or obstructed"
  ([the messages](../research/2026-12-22-printer-warnings.md)), so something over the lens is the likely
  cause (believed). A look at the printer settles it.
- What a normal picture of this camera measures, with the lights on, and with a black build plate.

## What is known about the camera

"Seen" is from the owner's H2S. "Believed" names its source.

| Fact | Standing |
|---|---|
| The H2S's status messages hold an `ipcam` part with the camera's address, `rtsps://<printer>:322/streaming/live/1`, and `1080p` | Seen, in [the first print's messages](../../delivery/simulator/scenarios/first_print_at_the_h2s.json), Sat 2026-12-05, and in the log up to Tue 2026-12-22 |
| The same messages say whether the lights are on, two chamber lights by name | Seen, same places. The chamber's lights read on in every message from Sat 2026-12-19 to Tue 2026-12-22, idle included |
| With LAN Only Liveview off, that address reads `disable` and the port closes at once | Believed: [OpenBambuAPI](https://github.com/Doridian/OpenBambuAPI/blob/main/video.md), from an H2S and an H2D. OrcaSlicer reads `disable` the same way and tells the user to turn the setting on |
| LAN Only Liveview does not need LAN Only Mode | Believed: [ha-bambulab](https://github.com/greghesp/ha-bambulab). PenguinSlicer needs LAN Only Mode in any case |
| A message to the printer switches each chamber light | Seen, Wed 2026-12-23: both went off, which the report said after 1.4 seconds, and on again, after 2.4 seconds. The pictures became a little darker and brighter again |
| Whether Developer Mode matters to the camera | Not known. The owner's H2S has it on |
| Login is the user `bblp` with the access code, over an encrypted connection | Seen, Wed 2026-12-23: by Digest, which sends a proof and not the code, over TLS 1.3 |
| 1680 by 1080, though the status messages say `1080p`. No sound | Seen, Wed 2026-12-23 |
| How many pictures a second | About 16 on average over a look of 12 seconds that the video did not fill, so somewhat more while it ran (seen) |
| The video is H.264, which the wizard's own decoder turns into a picture in Chromium 159 | Seen, Wed 2026-12-23, for all fifteen pictures |
| How often the video holds a complete picture, which sets the delay | Seen: the first at once, 1.1 to 1.4 seconds after the printer connector began to connect, about one second of it the secure connection; then one about every 1.5 seconds |
| Several connections one after another work | Seen: five in a row |
| The video stops 9 to 11 seconds after it began, with the connection left open | Seen in both looks that lasted long enough. The cause is not known: the reader sends nothing to keep the video going. One picture is taken long before |
| The camera's certificate names the printer's serial number, as its status port's does | Seen, Wed 2026-12-23 |

**Other models.**

| Models | Camera | In this design |
|---|---|---|
| H2S, X1 family, P2S and the other H2 models | The same address and setting (believed) | Built for all of them; only the H2S is calibrated |
| P1 and A1 families | Port 6000, ready-made JPEG pictures, 1280 by 720, no setting reported (believed) | The contract has a place for this form; built when such a printer is there to calibrate against |

**Bambu Lab's networking plugin** is not used. Bambu Studio and OrcaSlicer play a Bambu Lab printer's video through
that closed program, which Bambu Studio's own notes call non-free. Its licence text was
not found, so nothing here assumes a right to use or pass it on. The local address above is
reached without it, as ha-bambulab does, and without Bambu Lab's cloud. OrcaSlicer's code is not
copied.

**Tried for this design.** A camera reader of 63 lines of Python, with nothing but the standard library,
logged in to a fake camera written for the trial, joined its video partway and returned one
complete picture in 0.8 seconds. Chromium 159 turned such pictures into an image in 0.04 to
0.25 seconds. The fake shares its author's beliefs, so this proves the method and not the
H2S. The Rust version was not tried.

## The fake camera

The simulated printer has a camera (`delivery/simulator/camera.py`) that serves what the H2S was seen to
serve on Wed 2026-12-23, with a short fixed video of a drawn plate, of the H2S's size and with no real room in it.
Its other scenarios are:

- LAN Only Liveview off;
- a wrong access code;
- a camera that opens and sends nothing;
- a complete picture that comes late, one that comes a byte at a time, and pictures without end of which
  none is complete;
- a picture whose parameter sets come only in the video's description;
- a picture over the size limit;
- video in another format;
- a certificate with another serial number.

Each fact it rests on is marked seen or believed, like the rest of the simulated printer. Fast tests cover
the camera reader and the relay; the same delivery tests run against both printer connectors. One
test with real processes follows a picture from the fake camera to the page, because only that shows that the browser
can read what the printer connector sends.

The tests' browser must be able to show H.264. The Chromium the wizard's tests are pinned to (version
159) does; the older one also in the agent container (version 151) does not.

## The debug mode

A temporary way to try camera readers at the owner's H2S. The owner restarts the printer connector once;
after that, test scripts are sent from here, run at the printer connector, and their output and
pictures come back, as often as needed.

PenguinSlicer hands the same printer connector to other Onshape groups, so for everyone else running
sent code must be impossible:

- **Off unless asked for.** Only the command-line option `--debug-mode` turns it on. Without it the
  printer connector never asks for a script and has no path that runs one. The option is not
  remembered. The mode ends after 24 hours, or when the printer connector stops. The window
  says that it is on and until when, and shows each script as it runs.
- **Only the holder of PenguinSlicer's production credentials can send a script.** The key that signs
  scripts comes from the key that already seals every sign-in, so there is no new credential. No page,
  user or sign-in can send one.
- **The printer connector checks the signature itself.** It covers the printer connector, this one start
  of it, the printer, the time limit and the script. A fault in the relay's rules alone
  therefore runs nothing, and a script cannot be sent twice.
- **A script cannot get in the way.** It runs in a program of its own, one at a time, for at most five
  minutes, and is ended if it prints too much. None begins while a print is on its way to the printer.
- **A script reads the camera and switches the light, and nothing else.** It gets no way to send another
  command. A fence in its program refuses other addresses, other files on the computer and other programs.
  The light is put back when the script ends, however it ends.
- **The access code, serial number and address are replaced** in what comes back, and a file that
  holds one of them is not sent. A copy of each script stays beside the printer connector's settings.
- **Pictures** pass through the relay's memory and are dropped as soon as they are fetched, or after
  15 minutes. They go to no log, bucket or Sentry.

What remains possible: whoever controls PenguinSlicer's server, or holds its production credentials,
could send a script while the mode is on. They could already change the code every printer
connector fetches at its start. The fence stops mistakes, not a script written to get round it: such a script could
send the printer any command, since it is given the access code. A printer connector killed during a
script can leave the light changed.

**It is taken out when the calibration ends,** and is not carried into the Rust printer connector. Its
code is in files of its own; [the list](../../delivery/README-details.md#the-debug-mode-temporary)
says what to delete.

## The calibration run

The owner's one step is to start the printer connector with the debug mode on. Then one command here,
`make -C deploy camera-calibration OUT=<folder>`, takes the series:

1. one picture with the light as it is, and 12 seconds of video measured;
2. five pictures, one after another;
3. one picture with the lights off, then one with them on;
4. if the printer is printing, step 1 is the picture during a print, and step 3 is left out.

It is made to answer: the video's format, the wait for a complete picture, a picture's size, how the camera logs in,
whether its certificate names the serial number, whether the light's command works and how soon the
printer reports it, how dark a picture is with the light off, how much of the plate is in view, and
whether several pictures in a row work. The pictures go to a folder outside the repository and
are deleted once judged.

### What the calibration run found

It ran on Wed 2026-12-23 at 09:42 PT, with no print going, and was followed at 09:44 PT by one look of twenty
seconds with the lights left alone. The camera, its login, its video and the lights' command work as the design
believed; [the table](#what-is-known-about-the-camera) holds each fact. The design's figures stand: fifteen
seconds for a picture, and four for the light. Two things differ from what was believed: the
picture is 1680 by 1080, and a reader who connects gets a complete picture at once instead of waiting for the
next one.

**All fifteen pictures are almost black,** with some light at the top right corner. What the page does with such a
picture is [an open choice](#an-open-choice-a-picture-that-shows-nothing).

**Not yet known:**

- why the pictures are black, and whether a picture shows the build plate, how much of it, and how
  sharply. This needs somebody to look at the lens of the Live View camera, then one more look from here;
- whether a small part or a thin strip of plastic can be seen;
- a picture during a print;
- what the camera does with LAN Only Liveview off.

## What changes elsewhere

Built as the contracts say; they hold the names and shapes.

- **[The connector and the relay](../../contracts/connector-relay.md#a-camera-picture).** The ability
  `camera_picture`, the asks in a sync's answer, and the printer connector's request with the picture or
  the reason there is none. An earlier printer connector is never asked and prints as before; the page
  says that it needs a restart to take pictures.
- **[The wizard and the front server](../../contracts/wizard-front-server.md#a-camera-picture).** The
  printer object says whether a picture can be asked for and, if not, why. Two requests: ask for a
  picture, and fetch it by its id. A user can ask 20 times a minute, and an ask ends after 45 seconds.
- **[The architecture](../architecture.md#security).** Camera pictures are on the list of what never
  goes to Sentry, and Security says who may see the camera.
- **The documentation.** The printer-status page has the camera, and setting up a printer has LAN Only
  Liveview.
- **[Known future work](../plans/penguin-slicer-plan.md#known-future-work).** The entry on whether the
  plate is clear when a print starts names the camera.

### When a picture was taken

An answer to a warning may ask for a look first, so the moment a picture was taken has to be
trustworthy.

- **It comes from the capture, not from the request.** The printer connector says how many seconds after
  it was given the ask it took the picture. The relay adds them to the moment it first gave out the ask.
- **The two computers' clocks are never compared.** Any error makes the picture look older than it is, never
  newer.
- **The relay remembers for ten minutes** who was given which picture, when it was asked for and when it was
  taken. The picture itself is long gone. That it was given means that the server answered this user's request with it,
  not that they looked; the page holds a picture's id only once the browser has decoded it. After a restart it remembers nothing, and the user looks again.
- **Not covered:** a delay inside the camera itself, believed to be under a second.

### The work on warnings

[It](2026-12-22-printer-warnings-design.md) decides which warnings a user may pass over and where. This
design gives it two things. One is a picture of a named printer, in any printer state in which the printer
connector reaches the printer, a paused print included; the print card shows it beside the warning. The
other is the relay's answer to whether this user was given this picture of this printer, when it was first
asked for and whether it may be dark. A warning about the build plate, such as the H2S's "Foreign
objects detected on heatbed", is answered only after such a picture.

### The Rust printer connector

The camera reader needs only an encrypted connection and a small amount of parsing, with no video
library. It can be added to the Python printer connector, the Rust one or both, in any order, since the ability
says which printer connector has it.
