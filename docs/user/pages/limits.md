# Limits and figures

PenguinSlicer has a small number of fixed limits. Some keep one person's work from taking the
slicer away from everyone else, some keep lists short enough to choose from, and a few protect your
own work from being lost. This page lists each one with its figure and the reason for it, so that
you can plan around them instead of meeting them by surprise.

A few words used below:

- An [instance](glossary.md#instance) is one copy of a part placed for printing, so a part with a
  quantity of 4 counts as four instances.
- An [Onshape group](glossary.md#onshape-group) is the Onshape company or classroom whose users
  share one PenguinSlicer configuration and its printers.
- The [printer connector](glossary.md#printer-connector) is the small program, on a computer on
  the same network as your printers, that passes prints from PenguinSlicer to them.
- A [sliced file](glossary.md#sliced-file) is the result of a slice: the file the printer prints
  from.
- The [printer-status icon](glossary.md#printer-status-icon) is the word at the top right of the
  panel that shows what the printer is doing, and it opens the
  [printer details](glossary.md#printer-details).
- The [configuration area](glossary.md#configuration-area) is the view behind the gear where
  everyone in the Onshape group edits its printers, filaments and profiles.

## The limits

| Limit | Figure | Why it exists |
|---|---|---|
| Instances printed together | 150 <!-- figure: max_instances --> | Each instance is placed and checked on its own, and the slicer's time and memory grow with every one. |
| Different parts printed together | 25 <!-- figure: max_parts --> | Every different part is a file the slicer reads and checks before it starts. |
| A part's file size | 7.5 MB <!-- figure: part_bytes --> | A larger STL file is usually a part exported at a far finer resolution than a printer can show, and it slows every step that reads it. |
| A sliced file's size | 50 MB <!-- figure: sliced_file_bytes --> | The sliced file is stored on PenguinSlicer's server and sent to the printer whole, so its size is bounded. |
| How long a sliced file is kept | 2 hours <!-- figure: sliced_file_kept_h --> | Sliced files are kept on PenguinSlicer's server only while you are likely to send them. The two hours count from the end of the slice, or from the end of its last print. |
| Filaments in a configuration | 20 <!-- figure: filaments_max --> | Every filament is in the Settings step's Filament menu, which is meant to stay short enough to choose from. |
| Profiles of one filament | 20 <!-- figure: profiles_max --> | The same, for the Profile menu. |
| A name's length | 40 characters <!-- figure: name_chars --> | Names of printers, printer connectors, filaments and profiles appear in the panel's menus and lines, which can be 320 pixels wide. |
| Nozzles listed for one printer | 8 <!-- figure: nozzles_max --> | Enough for every size and flow a printer can take. |
| Printers on one printer connector | 10 <!-- figure: printers_per_connector --> | One printer connector stays connected to each of its printers all the time, on one computer. |
| Printer connectors in an Onshape group | 20 <!-- figure: connectors_max --> | A bound well above what one Onshape group needs. |
| Saved changes the History keeps | 100 <!-- figure: history_kept --> | The newest saves are the ones you are likely to want back; older ones are let go. |
| How long a print's ending stays news | 12 hours <!-- figure: news_window_h --> | For this long after a print ends, the printer-status icon carries a mark until you have seen how it ended. |
| Work kept in the browser with no tab open | 12 hours <!-- figure: part_wait_h --> | Parts you were working on stay in your browser for a new tab to pick up; after 12 hours unused they are removed, to free the browser's space. |

## What each limit means in practice

### Instances and different parts

The Parts step refuses a part that would take you past 25 different parts, and holds you on the
Parts step while you have more than 150 instances. Lower some quantities and print the rest later.
The slicer checks the same limits again, so a slice never starts past them. See
[The Parts step](parts-step.md#limits).

### A part's file size

A file over 7.5 MB is refused when you add it, before anything is sent. Export it again at a
coarser resolution.

### A sliced file's size and how long it is kept

A slice whose result would be larger than 50 MB fails at the Preview step. Remove some instances
and slice again.

Two hours after a slice ends, its sliced file is removed from PenguinSlicer's server, and the
Preview step says the slice has expired. Your parts, layout and settings stay; press
**Slice again** to make a new one. A sliced file sent to a printer is kept until two hours after
that print ends. A file you downloaded is yours to keep. See
[The Preview step](preview-step.md#two-hours-then-expired).

### Filaments, profiles and names

Add a filament in the configuration area is off once the configuration would hold more than 20
filaments, counting the ones you ticked. A filament holds at most 20 profiles. A name of a printer,
a printer connector, a filament or a profile has 1 to 40 characters, and what a profile is for has
1 to 120. See [Filaments and profiles](filaments-section.md).

### Nozzles, printers and printer connectors

A printer lists at least 1 and at most 8 nozzles. A printer connector serves at most 10 printers:
pair a second printer connector for more. An Onshape group pairs at most 20 printer connectors. See
[Printers, printer connectors and nozzles](printers-section.md#limits).

### The History

The History keeps the newest 100 saved changes. Download a save as a file if you want to keep it for
longer. See [The configuration area and the History](configuration-area.md#the-history).

### News of a print's ending

A print's ending is news for 12 hours from when it ended: the mark on the printer-status icon, and
the line that leads the Send step. After that the printer details still show how the last print
ended, as an older, grey line. See
[The printer-status icon and the printer details](printer-status.md#the-badge).

### Work kept in the browser

Your parts, layout and settings are kept in the browser as you work, so a refresh or a closed tab
loses nothing. A new tab picks up the most recently used work that no other tab has open, if it was
used less than 12 hours ago. Older work that no tab holds is removed.

## Other figures you may meet

These are not limits you plan around, but you may see them in a message:

- On the Layout step, instances must stand at least 5 mm apart, or 12 mm apart while supports are
  on, which they are in every built-in profile. Supports need room between parts. See
  [The Layout step](layout-step.md#placement-rules).
- You can follow at most four slices and prints at once across your browser's tabs. Close another
  tab that is slicing or printing to follow one more.
- When you add a printer, the printer connector waits up to 15 seconds for an answer at the IP
  address you typed, and the page follows the addition for up to 10 minutes.
- Put back from a file reads a file of at most 300 kB.
- The pairing code a printer connector shows is good for 15 minutes; it shows a new one when the
  old one runs out.
- PenguinSlicer counts a printer connector as offline when it has not heard from it for 2 minutes.
- When PenguinSlicer's server is slow or cannot be reached, the wizard retries by itself, waiting
  from 1 second up to 1 minute between tries, and says so on the line under the step tabs.
