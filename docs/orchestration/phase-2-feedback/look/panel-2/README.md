# Pictures of batch panel-2: the slicing card, sizes, a failure of the service, no printer paired

The built wizard, whole panel, at 320 and 680 px, from the fake front server, made by
`make -C wizard look-panel-2` (`wizard/tests_browser/look_panel_2.py`). The
[index](index.html) shows each state at both widths side by side. What each shows, by the
feedback item of [the owner's feedback](../../../../phase-2-review-feedback.md) it answers;
[the batch's record](../../records/panel-2.md) says what was built.

| Pictures | What they show | Item |
|---|---|---|
| [320](320-slicing-late.png), [680](680-slicing-late.png) | The slicing card about 6:40 into a slice whose report expected 75 seconds: "98% Writing the sliced file" and the time elapsed, nothing more. No time left, no "finishing", no "taking longer than the expected"; the ring stays blue | 15 |
| [320](320-slicing-news.png), [680](680-slicing-news.png) | The same card once its progress stream has been silent past its limit: the figures stop, the stage says "(last heard)", and after the time taken, in amber, "no news since …", the one thing that now stands in the mockup's place for the time expected | 15 |
| [320](320-service-failure.png), [680](680-service-failure.png) | A slice ended by a failure of the service (the slicer stopped from outside, which may succeed sent again): the red message in the service's words, "Something went wrong inside PenguinSlicer." and "Tell the PenguinSlicer team what you were doing when it happened.", **Slice again** only, no Back button, no Details | 21 |
| [320](320-over-size.png), [680](680-over-size.png) | A file of 7,864,321 bytes, one over 7.5 × 1,048,576, refused before it is read: "bracket.stl is 7.6 MB. PenguinSlicer takes parts up to 7.5 MB, so it was not added.", with "Your other parts are fine." and the remedy; no triangle count | 20 |
| [320](320-downloaded.png), [680](680-downloaded.png) | The Send step after Download of a sliced file of exactly 52,428,800 bytes: the notification reads "Downloaded the sliced file of 2 instances (50 MB)." | 20 |
| [320](320-no-printer.png), [680](680-no-printer.png) | The Send step with no printer paired: the amber message "Sliced file cannot be sent directly to printer." and the one sentence "Follow these instructions to pair a printer with PenguinSlicer.", all of it a link (in the panel's blue, as the mockup draws a link in a message) to the page of instructions on GitHub, opening in a new tab; Download the sliced file below; the printer-status icon at the top right, from which the printer details and pairing open | 17 |
