# Mockup round 5: the summary at the top, and leaving a task

Two changes to [the mockup](../../mockups/before-other-groups/README.md), served at
`http://127.0.0.1:6240/index.html`. Nothing else in the mockup was changed.

## What changed

**1. The printer and the nozzle are in the summary at the top of the step** (section 11 of
[the owner's feedback](owner-feedback.md)). On every step from Settings on (Settings, Layout,
Preview with its slicing card and result, and Send), the summary under the step bar is:

```
5 parts, 16 instances
PETG · Structural  [+1 change]
Shop H2S · 0.6 mm High Flow nozzle
```

- With no printer the printer is the printer type: "Bambu Lab H2S · 0.6 mm High Flow nozzle".
- With no nozzle chosen the nozzle reads "Nozzle not known", the mockup's existing words. No
  screen of the mockup reaches that state: the Settings step always chooses a nozzle (the
  fitted one, or the first of the list for a printer that has not reported its nozzle).
- The summary follows every choice as it is made: the Filament, Printer (or Printer type),
  Nozzle and Profile menus of the Settings step, the printer choice of the Send step, its
  "Go back to" link, the blue line's "Choose", and Slice for the fitted nozzle instead.
- The line under the Layout view holds only the sizes: "340 × 320 mm, up to 340 mm tall, 12 mm
  apart".
- Removed as repeats of the printer and the nozzle: the slicing card's "Slicing for Shop H2S ·
  0.6 mm High Flow nozzle" (now "0% Slicing") and the result's "Sliced for …" line. Kept: the
  Settings step's menus, the Send step's printer row with "Nozzle chosen" and "On Shop H2S now",
  and messages such as "Laid out for Alex's X1C, chosen on the Send step."

Why this form: it is the existing line "PETG · Structural" repeated in the same type, colour
and separator, so the four values read as one summary in the order filament, profile, printer,
nozzle. One line does not fit at 320 px ("PETG · Structural · Shop H2S · 0.6 mm High Flow
nozzle" is about 50 characters against about 45 that fit), so the form is two short lines,
filament and profile then printer and nozzle, used at every width so the summary never changes
shape when the panel is widened. The longest line the setups produce, "Bambu Lab X1 Carbon ·
0.4 mm standard nozzle", fits at 320 px without being cut.

**2. A task asks before it is left once something was typed.** In Add a printer connector, Add
a printer, Add a filament and Add a profile, leaving by the back button, by another section or
by Close shows the amber question the forms use, at the top of the task: "Leave Add a printer
connector? What you typed is not kept." with **Leave** and **Keep going**. Keep going stays with
what was typed; Leave goes where the user asked. A task with nothing typed leaves at once.
What counts as typed: any text in a task's fields; in Add a filament, words in the search or a
filament ticked (the Brand, Material and Printer menus do not count). A new link in the index,
`leave-task`, opens the question for Add a printer connector with a code typed, by Close.

## What was checked

All with `playwright-cli`, the browser's cache disabled.

- **The steps:** each screen of the index's Settings, Layout, Preview and Send groups (but the
  Parts step's upload area), in every setup it opens in, at 320, 480 and 640 px: 147 openings,
  no script error, `document.documentElement.scrollWidth === clientWidth` on every one, and no
  line of the summary cut short. The summary's text and the Layout line's text were read on
  each.
- **A walk by real clicks** in each setup at each width: on the Settings step the filament,
  the printer (Several printers) or printer type (No printer), the nozzle and the profile
  changed in turn, the summary read after each; then Next to Layout (summary and sizes line),
  Preview while slicing ("0% Slicing") and sliced, and Send. No script error.
- **The tasks:** each of the four tasks in every setup it exists in, at 320 and 640 px, left by
  Close, by the back button (not Add a filament, which is a section) and by another section,
  each once with nothing typed (left at once) and once with something typed (the question with
  exactly those words and buttons, Keep going keeps the typed value, then Leave goes where
  asked): 104 cases, all passing, no script error.
- **Pictures looked at:** the Settings step and its Printer menu at 320 px, the Layout step at
  320 px, the Preview step with no printer at 640 px, the Send step with another nozzle fitted,
  with no nozzle reported and with a changed setting at 320 px, and the task's question at 320
  and 640 px.
- **Pictures replaced** in `screens/`, same names: the 62 pictures of Settings, Layout, Preview
  and Send screens (31 states at 320 and 640 px). Added: `several-leave-task-320.png` and
  `several-leave-task-640.png`.

## What does not work, or may surprise

- Below 480 px a task has no list of sections (the band shows the back button and the title),
  so there a task is left only by the back button or Close. That was so before this round.
- Add a printer type for download is not given the question: its fields are menus that start
  filled, so nothing is typed there.
- The summary names the nozzle chosen, not the one a printer reports. When a printer type with
  no High Flow nozzle is picked at the Send step with a High Flow nozzle chosen
  (`send-no-hf`), the summary reads "Alex's A1 · 0.6 mm High Flow nozzle" while the Send step's
  line says to choose another nozzle on the Settings step.
