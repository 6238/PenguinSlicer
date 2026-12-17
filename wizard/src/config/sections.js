// The configuration area's sections (editing an Onshape group's configuration's details, "The
// configuration button and the area"): the one interface between the area's frame (area.js, 2W1)
// and each section it lists (Printers from stage 2, a filament's section and History from stage
// 3), so that the frame and the sections are built at the same time.
//
// A section is an object:
//   id        a name of lower case letters and underscores, unique in the registry ('printers')
//   label     the words of its row in the list and in the band's menu ('Printers')
//   first     the id of the screen the section opens on
//   screens   {<screen id>: draw}, each draw(host, params) drawing one screen in the host the frame
//             gives it, and returning nothing or {close()}, called when the screen is left
//
// The host (the frame's, 2W1; tests/fakes/config-host.js stands for it) is what a screen draws in.
// Every method but body() returns nothing:
//   body()                       the element the screen's content goes in
//   title(text, line)            the screen's title and the line under it (line may be null)
//   back(label, open)            the back button, naming where it goes ("Printers"); open() goes
//   form({dirty, valid, save, revert})
//                                the screen's one form (configForm): dirty() and valid() read by
//                                the foot and the one guard on every way off; save() resolves to
//                                true when saved, revert() puts the form back; the foot is
//                                redrawn when the screen calls changed()
//   changed()                    the form's dirty or valid may have changed: redraw the foot
//   confirm({question, line, yes, no, onYes})
//                                a confirmation in place of the foot
//   open(section, screen, params)
//                                moves to another screen, through the guard
//   tell({kind, text})           a message in the screen's own place (green after a save)
// and carries `context`, {api, store, clock, storage}, the page's own modules.

const ID_RE = /^[a-z][a-z_]*$/;
const HOST_METHODS = ['body', 'title', 'back', 'form', 'changed', 'confirm', 'open', 'tell'];
export { HOST_METHODS };

// Whether a section has the shape above; throws naming what is wrong.
export function checkSection(section) {
  if (!section || typeof section !== 'object') throw new Error('a section is an object');
  if (typeof section.id !== 'string' || !ID_RE.test(section.id)) throw new Error(`a section's id is lower case letters and underscores: ${section.id}`);
  if (typeof section.label !== 'string' || !section.label.trim()) throw new Error(`the section ${section.id} has no label`);
  if (!section.screens || typeof section.screens !== 'object') throw new Error(`the section ${section.id} has no screens`);
  for (const [name, draw] of Object.entries(section.screens)) {
    if (typeof draw !== 'function') throw new Error(`the screen ${section.id}.${name} is not a function`);
  }
  if (typeof section.first !== 'string' || !(section.first in section.screens)) throw new Error(`the section ${section.id} opens on no screen of its own`);
  return section;
}

// createSectionRegistry(): the sections the area lists, in the order registered.
//   register(section)  adds it (checked); a second section of one id throws
//   sections()         every section, in order
//   section(id)        one section, or null
export function createSectionRegistry() {
  const sections = [];
  return {
    register(section) {
      checkSection(section);
      if (sections.some((s) => s.id === section.id)) throw new Error(`a section ${section.id} is registered already`);
      sections.push(section);
      return section;
    },
    sections: () => [...sections],
    section: (id) => sections.find((s) => s.id === id) ?? null,
  };
}
