# The printer's camera: design

**Draft, Tue 2026-12-22.** Nothing here is built. Four choices are the owner's, under
[Choices for the owner](#choices-for-the-owner); the rest of the text is written as their
recommendations would have it.

**Terms.** A **camera picture** is one still picture from the printer's camera. A **picture
request** is one user asking for one. **LAN Only Liveview** is the setting on the printer's
touchscreen that lets programs on its network see the camera. The **camera switch** is
PenguinSlicer's own on or off for one printer's camera. The **printer connector** and the
**relay** are as in [the architecture](../architecture.md#printers).

## Short answer

A user presses **Show the camera** and sees one camera picture, taken at that moment, with its
time. It is enough to judge whether the plate is clear and whether a warning can be passed over.

- **The H2S allows it now.** It serves its camera on the local network by a standard protocol,
  with the access code the printer connector already holds. The owner's H2S
  reported LAN Only Liveview on, with the camera's address, in every status message kept from
  Sat 2026-12-19 to Tue 2026-12-22.
- **No video program is needed.** The printer connector takes one complete picture out of the
  camera's video and passes it on as it is. The user's browser, which can already show such
  video, turns it into a picture.
- **It is a small addition to either printer connector,** Python or Rust, and costs almost
  nothing to run.
- **The riskiest part is untested:** nobody has yet read a picture from the real H2S this way.
  One run at the printer settles it, [before anything is built](#the-calibration-run).

## What a user sees

**Show the camera** is in three places: the printer details, the Send step while the printer is
free, and beside a printer's warning, where
[the work on warnings](#the-work-on-warnings) places it.

Pressing it shows "Taking a picture…", then the camera picture with "Taken at 4:12:07 pm" and a
button **Take a new picture**. A picture more than a minute old says how old it is. Nothing is
fetched until someone presses, and the picture goes when the user closes it.

Under the picture: "Look at the whole plate. Thin or clear plastic may not show."

When the printer reports that its light is off, the page adds: "The printer's light is off, so
the picture may be dark."

| When there is no picture | What the page says |
|---|---|
| LAN Only Liveview is off | "The printer is not sharing its camera. On the printer's touchscreen, turn on LAN Only Liveview." |
| The camera switch is off | "The camera is turned off for Shop H2S. You can turn it on in the Printers section." |
| The printer connector is of an earlier version | "Restart the printer connector to use the camera." |
| The picture did not arrive | "The printer connector could not get a picture from the printer." and **Try again** |
| The browser cannot show it | "This browser cannot show the picture. Try Chrome." |

A model whose camera PenguinSlicer cannot read shows no button. A failed picture never blocks a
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
- **The camera is open only while a picture is taken.** The connector gives up after 15 seconds
  (*proposed*). Taking a picture never delays a sync, a print or a stop.
- **One picture at a time for each printer.** Two users who ask together get the same picture.
  Bambu Lab's cameras are reported to cope badly with several viewers at once.
- **The browser does the conversion.** So neither the printer connector nor the server carries
  video software, and the server, which holds PenguinSlicer's credentials, never opens video
  sent from outside.
- **A deploy loses at most a request.** Picture requests are kept only in the relay's memory. When
  a request is lost, the page asks again by itself, once.

### Still, repeated stills or live video

| | One picture on request | A new picture every 5 seconds | Live video |
|---|---|---|---|
| Is the plate clear? Can I pass over this warning? | Yes | Yes | Yes |
| Is the print going wrong right now? | Yes, by asking again | Yes | Yes |
| Is something moving, or how did it happen? | No | Hardly | Yes |
| Delay while idle | A few seconds | A few seconds, then up to 5 s old | A few seconds to start, then about a second |
| Data for 10 minutes of watching | 0.25 MB a picture | 30 MB | 300 to 600 MB |
| Cost at Railway's $0.05 a GB sent | 1,000 pictures: about 1 cent | About 0.2 cents | 1.5 to 3 cents for each viewer |
| Load on the shop's internet connection | Nothing to notice | 0.4 Mbit/s | 4 to 8 Mbit/s going out the whole time |
| Added to the printer connector | One small camera reader | The same | The reader, plus a lasting stream to the relay |
| Added to the server | One request each way | The same | A new kind of long connection, which every deploy breaks |

The sizes are estimates: a test picture made for this design, 1920 by 1080, took 0.06 to 0.28 MB,
and the video figures assume 4 to 8 Mbit/s. The H2S's own figures come from
[the calibration run](#the-calibration-run).

Money decides nothing here. Live video costs build effort and a connection that does not fit
continuous deployment, and it answers neither of the two questions better.

## Who may see it, and what is kept

A camera in a workshop or a home may show people.

- **Who:** signed-in users of the printer's Onshape group, the same people who may send to the
  printer and stop its prints. There are no permissions within a group.
- **Consent:** the camera switch is off until a user of the group turns it on for that printer, in
  the Printers section. The screen says: "Everyone in your Onshape group will be able to see what this
  printer's camera sees." Turning it on or off is recorded in the configuration's history with
  the user's name.
- **The person at the printer has the last word.** With LAN Only Liveview off on the
  touchscreen, no picture can be taken, whatever PenguinSlicer's switch says.
- **Kept:** no camera picture is stored. The relay holds one in memory until it is fetched, at most
  two minutes (*proposed*). No picture goes to the log, Sentry or the state bucket.
- **Recorded:** each picture request writes a log line: who asked, for which printer, how long it took,
  the picture's size and format, or why it failed.
- **The access code** goes only to the printer connector's own address for the printer, never
  to an address read from a message, and only after the camera's certificate names the right
  serial number.

## Choices for the owner

### 1. What the first version shows

What it is: which column of [the table above](#still-repeated-stills-or-live-video) is built.
Today PenguinSlicer shows no picture at all.

- **One picture on request.** The user presses for each picture. Least to build.
- **A new picture every 5 seconds while the view is open.** The user can watch. It uses the same
  parts, with a timer in the page and a stop after a few minutes. It opens the printer's camera
  again and again, and whether the H2S minds that is not known.
- **Live video.** The user sees movement. It is by far the most to build and keep working.

**Recommendation: one picture on request.** Repeated pictures can be added later without changing the printer
connector.

### 2. Whether the camera starts on or off

What it is: what happens for a printer already set up, on the day this ships. The owner's H2S has
LAN Only Liveview on, so its pictures would be available at once.

- **Off until a user turns it on, for each printer.** Nobody's workshop appears without someone in the
  group deciding it. A remote user who meets a warning may first have to turn it on, which any user of
  the group can do from anywhere, including without asking the person at the printer.
- **On wherever the printer shares its camera.** Nothing to set up. A person who turned on LAN Only Liveview
  for another program would now be showing the camera to the whole Onshape group, perhaps unaware.
- **Turned on only at the printer connector's computer.** The strongest consent, since a remote
  user cannot do it. It needs a step at that computer for each printer.

**Recommendation: off until a user turns it on.** If printers in people's homes are the main worry, the
third is the safer choice.

### 3. Whether pictures are kept

What it is: PenguinSlicer's rule is to record everything until there is a reason not to. Here
privacy is a reason.

- **Never kept.** Nothing to leak and nothing to explain. If a user passes over a warning and the
  print fails, nobody can look at what they saw.
- **Kept for a few days in the log bucket.** Such a case can be looked into, and real pictures would
  improve the fake camera. Anyone who can read the bucket, the coding agents included, could
  see people in them, and the page must say that pictures are kept.
- **Kept only when a user sends one with a problem report.** Consent each time, but there is no
  such report to attach it to today.

**Recommendation: never kept,** with the log line of who asked and when.

### 4. The printer's light

What it is: with the light off the picture may be useless. The printer reports whether its light is on,
and other programs switch it by a message to the printer. PenguinSlicer never does. On the
owner's H2S the light was reported on in every message of the last four days.

- **Say that it is off.** Nothing more to build. A remote user can do nothing about it.
- **A button, Turn on the light.** The remote user can see. The printer connector learns a new command,
  and the light stays on until someone turns it off.
- **Turn it on for each picture, then off again.** No button, but the light flashes in a room where someone may
  be, and a lost connection could leave it on.

**Recommendation: say that it is off,** and add the button if dark pictures turn out to be common. How
dark they are is one of the calibration run's questions.

## What is known about the camera

"Seen" is from the owner's H2S. "Believed" names its source.

| Fact | Standing |
|---|---|
| The H2S's status messages hold an `ipcam` part with the camera's address, `rtsps://<printer>:322/streaming/live/1`, and `1080p` | Seen, in [the first print's messages](../../delivery/simulator/scenarios/first_print_at_the_h2s.json), Sat 2026-12-05, and in the log up to Tue 2026-12-22 |
| The same messages say whether the lights are on | Seen, same places. The chamber's lights read on in every message from Sat 2026-12-19 to Tue 2026-12-22, idle included |
| With LAN Only Liveview off, that address reads `disable` and the port closes at once | Believed: [OpenBambuAPI](https://github.com/Doridian/OpenBambuAPI/blob/main/video.md), from an H2S and an H2D. OrcaSlicer reads `disable` the same way and tells the user to turn the setting on |
| LAN Only Liveview does not need LAN Only Mode | Believed: [ha-bambulab](https://github.com/greghesp/ha-bambulab). PenguinSlicer needs LAN Only Mode in any case |
| Whether Developer Mode matters to the camera | Not known. The owner's H2S has it on |
| Login is the user `bblp` with the access code, over an encrypted connection | Believed: OpenBambuAPI, ha-bambulab |
| 1920 by 1080, up to 30 pictures a second | Believed: Bambu Lab's H2S questions page, read only as a search result |
| The video is H.264 | Believed: Bambu Studio's player handles only H.264 and single JPEG pictures; a SimplyPrint help page shows H.264 for this address |
| How often the video holds a complete picture, which sets the delay | Not known |
| The camera's certificate names the printer's serial number, as its status port's does | Not known |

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

The simulated printer gains a camera beside its status port and file port. It serves a short fixed video of a drawn
plate, with no real room in it. Its scenarios are:

- LAN Only Liveview off;
- a wrong access code;
- a camera that opens and sends nothing;
- a complete picture that comes late;
- a picture over the size limit;
- video in another format;
- a certificate with another serial number.

Each fact it rests on is marked seen or believed, like the rest of the simulated printer. Fast tests cover
the camera reader and the relay; the same delivery tests run against both printer connectors. One
test with real processes follows a picture from the fake camera to the page, because only that shows that the browser
can read what the printer connector sends.

The tests' browser must be able to show H.264. The Chromium the wizard's tests are pinned to (version
159) does; the older one also in the agent container (version 151) does not.

## The calibration run

One run, before the build, because everything above depends on it. It needs the owner's H2S and a
computer on its network. The camera reader from the trial becomes one command, which takes a few pictures and prints the
figures. The person there presses Enter between these:

1. An empty plate, light on.
2. The same, light off.
3. A small part on the plate, then a thin strip of plastic.
4. LAN Only Liveview off, then on again.
5. During a print, whenever one next runs.

It answers: the video's format, the wait for a complete picture, a picture's size, the certificate's serial number, how
much of the plate is in view, how dark a picture is with the light off, whether taking pictures disturbs a print, and
whether several pictures in a row work. The pictures stay on that computer unless the owner passes
them on.

If the format is not H.264, or no complete picture comes within a few seconds, the conversion in the browser is the part of the
design to look at again.

## What changes elsewhere

**[The connector and the relay](../../contracts/connector-relay.md).** An addition, with the names
*proposed* until the contract is written:

- A new ability, `camera_picture`. The relay asks only a printer connector that lists it, and a
  connector uses the new route only with a relay that lists it. An earlier printer connector is
  called out of date, by the existing rule, and prints as before.
- The sync answer gains `pictures_asked`, a list of
  `{"id", "printer", "camera": {"form": "rtsps", "port": 322, "path": "/streaming/live/1"}}`. A waiting sync is
  answered at once for one. The relay reads the form, port and path from the printer's report; the connector
  adds the printer's address, which it alone holds, and refuses a form it does not know. `jpeg` is
  the form kept for the P1 and A1 families.
- A new route, `POST /printer/connector/pictures/<id>`, takes the picture as
  `video/h264` (one complete picture with what is needed to decode it) or `image/jpeg`, at most
  2 MB, or a JSON body with the reason there is none: `camera_off`, `login_refused`,
  `other_serial`, `no_picture`, `too_large` or `unknown_format`. A repeat is harmless.
- `ipcam` and `lights_report` join the list of keys kept when a printer's report is cut.

**[The wizard and the front server](../../contracts/wizard-front-server.md).** The printer object says whether a
camera picture can be asked for and, if not, why. Two requests are added: ask for a picture, and fetch it by its
id. Both follow the rules of every printer request, with a limit on asks for each user.

**[The architecture](../architecture.md#security).** Camera pictures join the list of what never
goes to Sentry. Security says who may see the camera.

**The documentation.** Setting up a printer gains LAN Only Liveview and the camera switch.

**[Known future work](../plans/penguin-slicer-plan.md#known-future-work).** The entry on whether the plate is clear
when a print starts says the camera is not verified; the calibration run changes that.

### The work on warnings

It decides which warnings a user may pass over and where. This design gives it one thing to place:
the **Show the camera** view for a named printer, which works in any printer state in which the
printer connector reaches the printer. Whether a user must look before passing over a warning is
that work's question. The H2S's own warning "Foreign objects detected on heatbed" is the clearest
case for the picture.

### The Rust printer connector

The camera reader needs only an encrypted connection and a small amount of parsing, with no video
library. It can be added to the Python printer connector, the Rust one or both, in any order, since the ability
says which printer connector has it.
