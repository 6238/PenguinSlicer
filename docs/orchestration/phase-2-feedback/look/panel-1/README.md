# Pictures of batch "panel-1": the Parts step, the Settings step and advanced settings

The built wizard's whole panel at 320 px and 680 px wide, after the owner's phase 2 review
(feedback items 1 to 9 and 27 of [the owner's feedback](../../../../phase-2-review-feedback.md)).
Made by `make -C wizard look-panel-feedback` (the script is
`wizard/tests_browser/look_panel_feedback.py`) against the fake front server. Open
[index.html](index.html) to see each state at both widths side by side. The build record is
[panel-1](../../records/panel-1.md).

| Pictures | What they show |
|---|---|
| `320-parts-holds.png`, `680-parts-holds.png` | The Parts step with 25 parts, one of them 130 times, and a twenty-sixth part refused. The two messages that hold the user sit at the top of the step, under its title, in one style: a white box, a pale red outline, a red left edge and a red first line. "154 instances are too many to print together." has no close button, since it lasts while it is true; "Up to 25 different parts can be printed together, so Gusset Plate was not added." has a ×. No "plate" in either (item 2). The list of parts is one column; at 680 px the step stops at 480 px and stays at the left (item 3) |
| `320-remove-all.png`, `680-remove-all.png` | The button "Remove all parts" under the list, and its confirmation: "Remove all parts?", with Cancel (first, focused) and Remove all (item 1). At 680 px the list is one column, 480 px wide |
| `320-settings-step.png`, `680-settings-step.png` | The Settings step with no change: Filament, Profile and the four quick changes in one column, at most 480 px wide, held at the left at 680 px (item 4). Each menu draws its chevron 12 px in from its right edge, with room before it (item 5). The button reads "Advanced settings" (item 9) |
| `320-settings-changed.png`, `680-settings-changed.png` | Infill set to 20 % and Walls to 5, two of the new values (item 6): the menus marked as changed, the caution and the changes box ("2 settings changed from Standard"), whose "Advanced settings" button is below the picture's edge |
| `320-advanced-top.png`, `680-advanced-top.png` | Advanced settings opened from the changes box, on the slice service's real table less the four text settings not offered (334 settings, item 27). Below 480 px each section's heading is a tinted band across its card; each setting group's heading is small capitals in grey, semi-bold, with no rule under it and more space above than below; the chevrons and the rows are as they were (item 8). From 480 px the rail names the sections |
| `320-advanced-scrolled.png`, `680-advanced-scrolled.png` | Advanced settings scrolled deep into Speed, its first rows 300 px above the top of the list, so the rows seen are from the middle of the section. At 320 px the Speed band is pinned flush with the top of the list, over the rows scrolling under it; at 680 px the column's heading "Speed" is pinned the same way (item 8; the script checks that the heading sits at the top of the list before it takes the picture). Every value box and menu shares one right edge, "mm/s or %" included, which takes two lines: the unit, then "or %" (item 7) |
| `320-layout-alert.png`, `680-layout-alert.png` | The Layout step with two instances 2 mm apart. The line of problems at the top of the step is drawn in the style of the messages that hold the user: white, the pale red outline, the red left edge, its first problem semi-bold in red (item 2). Its height is unchanged, so the view does not move |
