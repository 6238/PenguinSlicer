# A Prusa printer in PenguinSlicer: design

Written Tue 2026-12-29. What a builder needs beyond this page is in
[the details](2026-12-29-prusa-printers-design-details.md).

**Terms.** The **kind of printer** is Bambu Lab or Prusa. **PrusaLink** is Prusa's own program that
puts a printer on the network; on an MK3S+ it runs on a small Raspberry Pi computer attached to the
printer. The **printer connector** is PenguinSlicer's program on a Mac or a PC on the same network. An
**ability** is one thing a printer connector tells PenguinSlicer it can do.

## Short answer

- A group adds a **Prusa MK3S+** that runs PrusaLink through the printer connector it already has,
  beside its Bambu Lab printers. The screens, the states and the steps are the ones there are.
- A user picks PETG, switches between the two kinds of printer, slices, sends, follows the print and
  stops it.
- Nothing changes for a group that has only Bambu Lab printers.
- A printer connector that has run for weeks goes on as before. Only somebody who wants to add a
  Prusa through it is told what to do.
- **Nothing here has met a real Prusa yet.** What PrusaLink does was read in its source code. The
  pinned Orca Slicer has sliced one small part with all five built-in PETG profiles for this printer.

## What a user sees

| Screen | What is different for a Prusa |
|---|---|
| **Add a printer** | A new first field, **Kind of printer**: Bambu Lab (chosen, as today) or Prusa MK3S+. For a Prusa the fields are **Name**, **IP address**, **Username** and **Password**: the username and password of PrusaLink's own page. There is no serial number to type: PrusaLink tells it |
| **The printer's screen** | The same fields can be read and changed. One nozzle, 0.4 mm standard |
| **Settings** | The printer is in the Printer menu. With PETG chosen it can be picked, and the profile, the Layers and the user's changes stay. With PLA chosen it is greyed, with the words there are today |
| **Layout** | The plate is 250 × 210 mm and 210 mm high. Parts that no longer fit are marked, with **Lay out again**, as between two Bambu Lab printers |
| **Preview** | The same |
| **Send** | No choice of filament spool: the printer has one. No storage card line, no LAN Only Mode line |
| **The print card and the printer icon** | Preparing is not told apart from Printing, and there is no layer number. Percent and time left are there. A pause, a filament change or a printer that waits for a person reads "Waiting for a person", with "Look at the printer's screen." **Stop print** works while it prints and while it is paused |
| **Download** | The file ends in `.gcode`, which the printer can also print from its own card |

What a Prusa does not offer, and what stands there instead:

| Not offered | Instead |
|---|---|
| Answering a warning from the print card | "Look at the printer's screen." |
| The camera | No camera button |
| Stopping while the printer waits for a person | PrusaLink refuses it. "The printer refused to stop the print." and that it can be stopped on the printer's screen |
| Finding the printer again after its IP address changed | The user types the new one. A name such as `prusalink.local` can be typed in place of the IP address |
| PLA and other filaments, other nozzles, the multi-material unit, other Prusa models | Not offered. Another model is refused when it is added: "The printer at that IP address is not a Prusa MK3S+." |

When the printer is off but its Raspberry Pi is on, the page says so: "PrusaLink answers, but the printer
does not. Check that the printer is on and that its cable to the Raspberry Pi is in place."

## Printer connectors of different ages

People rarely restart a printer connector, so several versions always run side by side. PenguinSlicer goes
by the abilities each one names, never by its version or date. The Bambu Lab printers of an old one go on
working with no message at all.

When a user picks **Prusa MK3S+** for a printer connector that cannot add one, the fields do not appear.
In their place stands one of these, before anything is typed. Shop and Workshop are printer connectors:

| What PenguinSlicer knows | What the user reads |
|---|---|
| A restart gives Shop the ability | "Shop cannot add a Prusa printer yet. Restart it on its computer: it then brings itself up to date." and the link **How to restart the printer connector** |
| Shop runs on a Mac, and the new Mac program is not out | "Shop cannot add a Prusa printer yet. The printer connector for a Mac that can add one is not out yet, so a restart does not help. Look here again later." |
| Shop is the first kind of printer connector, the file `connector.py` | "Shop cannot add a Prusa printer. It runs from the file connector.py, which cannot do this. Download the printer connector again and run it in place of connector.py." and the link **How to run it** |
| It cannot tell which | "Shop cannot add a Prusa printer yet. Restart it on its computer. If this line is still here after that, the printer connector that can add one is not out yet for that computer." |
| Workshop of the same group can do it, whatever holds for Shop | One more line: "Workshop can add it." and the button **Add it to Workshop** |

Once Shop has the ability, the fields appear by themselves.

If a printer connector with a Prusa is put back to an earlier program, its Bambu Lab printers go on. The
Prusa reads Not connected with the same texts, "use" in place of "add", and comes back by itself with the
ability. Nothing has to be typed again.

## How the parts divide

```mermaid
flowchart TB
  W["Page"] --> F["Front server and relay"]
  F --> S["Slice service, Orca"]
  F <--> C["Printer connector"]
  C -->|"as today"| B["Bambu Lab printer"]
  C -->|"PrusaLink, HTTP"| P["Prusa MK3S+"]
```

- **The slice service** gets the MK3S+ and its PETG in the catalog, as data.
- **The printer connector** learns to talk to PrusaLink. A print goes through the same steps for both
  kinds: fetch, copy to the printer, ask PenguinSlicer's leave, start, follow.
- **The relay** reads PrusaLink's answers into the states there are, by a table.
- **The page** gets the kind in Add a printer, the new texts, and leaves out what a Prusa lacks.

## Decisions

- **One sliced file for both kinds.** PenguinSlicer goes on storing Orca's file. The printer connector takes
  the plain G-code out of it for a Prusa, and the front server does so for a download. The preview, the
  records and the storage need no second form.
- **PenguinSlicer keeps no password.** It is handled as the access code is: passed to the printer connector,
  kept only there, never in a log. PrusaLink never receives it in the clear either, only a proof of it.
- **The connector.py kind does not learn this.** It is the way back for Bambu Lab printers only.
- **The printer is shown as "Prusa MK3S+".** PrusaLink cannot tell an MK3S from an MK3S+, and Orca has one
  profile for both, so an MK3S works too and bears that name.

## Decisions to look at

### Username and password, not an API key

PrusaLink takes either. **Chosen:** the username and password, because every owner has them: PrusaLink
asks for them when it is set up, and they open its page. In the version most people run (0.8.1) there is
no API key until the owner makes one in its settings. **The other way** is one field in place of two, a key
that can be withdrawn without changing the password, and one more thing to do in PrusaLink first.

### Every built-in PETG profile, with its values as they are

**Chosen:** Structural, Pulley, Mount, Draft and G-Flex PETG are all offered on the MK3S+. Layers become
0.15, 0.20 and 0.30 mm. The nozzle is 240 °C (230 °C for G-Flex PETG and for the first layer) and the
plate 85 °C. Two values deserve a look:

- **Walls are thinner.** A profile gives a number of walls, and a 0.4 mm nozzle draws a thinner one. Six
  walls are 2.7 mm on this printer and about 3.7 mm on the H2S with its 0.6 mm nozzle. The same is true today of
  every Bambu Lab printer with a 0.4 mm nozzle.
- **Pulley's outer wall is faster than this printer's own.** The profile sets 60 mm/s, slow for an H2S. Orca's
  MK3S profile uses 25 mm/s at these layers. The printer can do 60, and whether the teeth come out true is
  not known.

**The other way** is a value for each kind of printer in a profile, a new idea in the configuration that every
group would meet, or a second set of PETG profiles, which would end "pick PETG and switch".

### A Prusa that moved to another IP address is not searched for

A Bambu Lab printer is found again by its serial number, which its secure connection shows to anybody.
A Prusa shows its serial number only after signing in. **Chosen:** the user types the new address, or a name
from the start. **The other way** is to sign in at every address of the network in turn, which sends a proof
of the password to every device there.

### The update of a printer connector is not announced to everybody

**Chosen:** the only person told that a printer connector lacks the ability is one who wants a Prusa.
**The other way** is a line for every group at every new ability, most of which it will never use.

## What is seen and what is believed

| | |
|---|---|
| **Seen** | Orca 2.4.2 slices the sample part for the MK3S with the five PETG profiles; the G-code is plain text and carries the right temperatures. PrusaLink's own source code, version 0.8.1 |
| **Believed** | Everything the real printer does: signing in, upload, start, the states, stop, a pause, a filament change, an unplugged printer |
| **Not known** | How long an upload takes to the Raspberry Pi; what PrusaLink answers when its storage is full; how the parts come out |

## Differences from what is built

- The contracts' shapes are under the headings "To be built: Prusa printers" in
  [the connector and the relay](../../contracts/connector-relay.md), [the page's contract](../../contracts/wizard-front-server.md),
  [the relay and its caller](../../contracts/relay-caller.md), [the sliced file](../../contracts/sliced-file.md)
  and [the slice service](../../contracts/slice-http-interface.md).
- The catalog holds Bambu Lab printers only, and the relay's sentences and tables assume that maker.
- The user documentation speaks of Bambu Lab printers only, and gains the Prusa where it does.
