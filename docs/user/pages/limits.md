# Limits and figures

PenguinSlicer has a small number of fixed limits. Some keep one person's work from taking the
slicer away from everyone else, some keep lists short enough to choose from, and a few protect your
own work from being lost. Each row gives the figure and the reason, so that you can plan around a
limit instead of meeting it by surprise.

## The limits

| Limit | Figure | Why it exists |
|---|---|---|
| [Instances](glossary.md#instance) printed together | 150 <!-- figure: max_instances --> | Each instance is placed and checked on its own, and the slicer's time and memory grow with every one. A part with a quantity of 4 counts as four. |
| Different parts printed together | 25 <!-- figure: max_parts --> | Every different part is a file the slicer reads and checks before it starts. |
| A part's file size | 7.5 MB <!-- figure: part_bytes --> | A larger STL file is usually a part exported at a far finer resolution than a printer can show, and it slows every step that reads it. |
| A [sliced file](glossary.md#sliced-file)'s size | 50 MB <!-- figure: sliced_file_bytes --> | PenguinSlicer stores the sliced file on its server and sends it to the printer whole. |
| How long a sliced file is kept | 2 hours <!-- figure: sliced_file_kept_h --> | PenguinSlicer keeps sliced files only while you are likely to send them. The two hours count from the end of the slice or from the end of its last print, whichever is later. |
| Filaments in a configuration | 20 <!-- figure: filaments_max --> | Every filament is in the Settings step's Filament menu, which has to stay short enough to choose from. |
| Profiles of one filament | 20 <!-- figure: profiles_max --> | The same, for the Profile menu. |
| A name's length | 40 characters <!-- figure: name_chars --> | Names of printers, [printer connectors](glossary.md#printer-connector), filaments and profiles appear in the panel's menus and lines, which are narrow in Onshape's right panel. |
| Nozzles listed for one printer | 8 <!-- figure: nozzles_max --> | Enough for every size and flow a printer can take. |
| Printers on one printer connector | 10 <!-- figure: printers_per_connector --> | One printer connector stays connected to each of its printers all the time, from one computer. |
| Printer connectors in a [configuration](glossary.md#configuration) | 20 <!-- figure: connectors_max --> | A bound well above what one [Onshape group](glossary.md#onshape-group) needs. |
| Saved changes each configuration's History keeps | 100 <!-- figure: history_kept --> | The newest saves are the ones you are likely to want back; PenguinSlicer removes older ones. |
| How long a print's ending stays news | 12 hours <!-- figure: news_window_h --> | For this long after a print ends, the [printer-status icon](glossary.md#printer-status-icon) carries a [badge](glossary.md#badge) until you have seen how it ended. |
| Work kept in the browser with no tab open | 12 hours <!-- figure: part_wait_h --> | Parts you were working on stay in your browser for a new tab to pick up. After 12 hours with no tab using them, PenguinSlicer removes them to free the browser's space. |
| How long a part's upload may take | 60 seconds <!-- figure: upload_s --> | An upload that has not finished by then is tried again, so a stalled connection does not hold the part for ever. At 7.5 MB, the largest part, it needs about 1 Mbit/s. |
| How long one slice may take | 240 seconds <!-- figure: slice_s --> | The slicer is shared by everyone, so a slice that runs past this is stopped and fails, rather than holding everyone else's slices back. |
| Slices running at once on the slicer | 1 <!-- figure: slices_running --> | One slice can take 1 to 2 GB of memory, so the slicer runs one at a time. |
| Slices waiting behind it | 4 <!-- figure: slices_waiting --> | A longer queue would mean a long wait with no end in sight; past it, a slice is refused and you slice again in a minute. |
| How long a print with no news is followed | 24 hours <!-- figure: quiet_print_h --> | When neither the printer connector nor the printer has said anything about a print for this long, PenguinSlicer stops following it and says it does not know how it ended. |
| How long a sign-in lasts unused | 30 days <!-- figure: sign_in_days --> | Each visit extends the sign-in by another 30 days, so you sign in again only after a month away from that browser. |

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

Two hours after a slice ends, PenguinSlicer removes its sliced file from its server, and the
Preview step says the slice has expired. Your parts, layout and settings stay; press
**Slice again** to make a new one. A sliced file you sent to a printer stays until two hours after
that print ends. A file you downloaded is yours to keep. See
[The Preview step](preview-step.md#two-hours-then-expired).

### Filaments, profiles and names

**Add a filament** in the [configuration area](glossary.md#configuration-area) is off once the configuration would hold more than 20
filaments, counting the ones you ticked. A filament holds at most 20 profiles. A name of a printer,
a printer connector, a filament or a profile has 1 to 40 characters, and what a profile is for has
1 to 120. See [Filaments and profiles](filaments-section.md).

### Nozzles, printers and printer connectors

A printer lists at least 1 and at most 8 nozzles. A printer connector serves at most 10 printers:
pair a second printer connector for more. A configuration holds at most 20 printer connectors. See
[Printers, printer connectors and nozzles](printers-section.md#limits).

### The History

The History keeps the newest 100 saved changes. Download a save as a file if you want to keep it for
longer. See [The configuration area and the History](configuration-area.md#the-history).

### News of a print's ending

A print's ending is news for 12 hours from when it ended: the badge on the printer-status icon,
and the line that leads the Send step. After that the
[printer details](glossary.md#printer-details) still show how the last print ended, in an older,
grey line. See
[The printer-status icon and the printer details](printer-status.md#the-badge).

### Work kept in the browser

PenguinSlicer keeps your parts, layout and settings in the browser as you work, so a refresh or a
closed tab does not lose them, with two exceptions:

- Work that no open tab has used for 12 hours is removed. A new tab picks up the most recently used
  work that no other tab has open, as long as it was used within those 12 hours.
- When a different person signs in on that browser, PenguinSlicer clears everything it kept there.

See [What the browser keeps](signing-in.md#what-the-browser-keeps).

## Other figures you may meet

These are not limits you plan around, but you may see them in a message:

- On the Layout step, instances must stand at least 5 mm apart, or 12 mm apart while supports are
  on, which they are in every profile of the [built-in default](glossary.md#built-in-default).
  Supports need room between parts. See
  [The Layout step](layout-step.md#placement-rules).
- You can follow at most four slices and prints at once across your browser's tabs. Close another
  tab that is slicing or printing to follow one more.
- When you add a printer, the printer connector waits up to 15 seconds for an answer at the IP
  address you typed, and the page follows the addition for up to 10 minutes.
- Put back from a file reads a file of at most 300 kB.
- Import from Bambu Studio or Orca Slicer reads presets of at most 1 MB each, zip files of at most
  1,000 entries, and at most 32 MB in one go, counted once the files are unpacked.
- You can take at most 20 pictures a minute with a printer's camera.
- The pairing code a printer connector shows is good for 15 minutes; it shows a new one when the
  old one runs out.
- PenguinSlicer counts a printer connector as offline when it has not heard from it for 2 minutes.
- The code that connects Claude is good for 15 minutes, and you can ask for 10 in an hour. What Claude
  works on for you is kept for 7 days after it was last used, the newest 20 of them. The limits above hold
  for Claude too. See [Print with Claude](claude.md#limits).
- When PenguinSlicer's server is slow or cannot be reached, PenguinSlicer retries by itself, waiting
  from 1 second up to 1 minute between tries, and says so on the line under the step tabs.
