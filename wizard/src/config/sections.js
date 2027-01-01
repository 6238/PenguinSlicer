// The configuration area's sections (editing an Onshape group's configuration's details, "The
// configuration button and the area"): the one interface between the area's frame (area.js)
// and each section it lists (Printers from stage 2, a filament's section and History from stage
// 3), so that the frame and the sections are built at the same time.
//
// A section is an object:
//   id        a lower case letter, then lower case letters, figures and underscores, unique in the
//             registry ('printers', 'filament_k3v9q2ma')
//   label     the words of its row in the list and in the band's menu ('Printers')
//   first     the id of the screen the section opens on
//   screens   {<screen id>: draw}, each draw(host, params) drawing one screen in the host the frame
//             gives it, and returning nothing or {close()}, called when the screen is left
// and optionally (unit 2W1, for stage 3's sections):
//   heading   a small label drawn before it in the list ("Filaments")
//   apart     true: a thin line before it in the list (History)
//   add       true: its row reads as an action, in blue (Add a filament)
//
// The host (the frame's, 2W1; tests/fakes/config-host.js stands for it) is what a screen draws in.
// Every method but body() returns nothing:
//   body()                       the element the screen's content goes in
//   title(text, line)            the screen's title and the line under it (line may be null)
//   back(label, open, {keep}?)   the back button, naming where it goes ("Printers"); open() goes,
//                                through the guard; with {keep: true} it keeps the form and goes
//                                at once, calling open({kept: true}) (a profile's advanced settings)
//   form({dirty, valid, save, revert})
//                                the screen's one form (configForm): dirty() and valid() read by
//                                the foot and the one guard on every way off; save() resolves to
//                                true when saved, revert() puts the form back; the foot is
//                                redrawn when the screen calls changed(); the spec may also carry
//                                name, task, button, leave and remove (src/config/form.js says
//                                each), remove.confirm being the confirmation Remove opens
//   changed()                    the form's dirty or valid may have changed: redraw the foot
//   confirm({question, line, yes, no, onYes})
//                                a confirmation in place of the foot (no: "Cancel" when not given)
//   open(section, screen, params, {done}?)
//                                moves to another screen, through the guard; screen null opens the
//                                section's first; {done: true} when the screen leaves by itself, its
//                                work done or its item gone
//   tell({kind, text})           a message in the screen's own place (green after a save)
//   refused({kind?, what, todo, gone?})
//                                what a save, an addition or a removal the screen made with its own
//                                request was refused with, beside what the screen itself draws: the
//                                area says it where the user is when they have left the screen, and
//                                keeps the screen as it was left (gone: its item is gone, so nothing
//                                is kept). Never a value the user typed as a secret
//   during(work)                 the screen left while work() is being answered is kept until then
//                                (the form's save() and a confirmation's onYes() need no such call)
//   groups({label, items, current, choose} | null)
//                                (unit 3A, for a profile's advanced settings, the one screen whose
//                                own groups stand in the list's place: rule 3's exception) while
//                                the screen is shown, `items` ({heading} or {id, label, count?})
//                                stand in place of the sections, as the list from 480 px and as
//                                the band's menu below it, whose button names the current item;
//                                `label` names the list for a screen reader ("Groups of
//                                settings"); choose(id) is called with the item chosen, after
//                                which the screen calls groups() again with its new `current`.
//                                null puts the sections back; leaving the screen does too
// and carries `context`, {api, store, clock, storage, configuration}: the clock and the storage are
// the page's own, and `api` and `store` are those of the configuration shown (view.js), so that a
// section reads and writes the one the area shows, whichever is in use:
//   configuration.current()      the configuration shown as last read (the
//                                answer of GET /api/configuration?shape=new), or null before it
//   configuration.save({apply, line, item, itemName, onItem, then})
//                                one press of Save (saving.js): resolves to true once saved, after
//                                which the area reads the configuration again, shows the line's
//                                green message and draws the screen again, or goes to `then`
//                                ({section, screen, params}); to false when refused, its message
//                                shown above the foot (Save again and Revert after a conflict)
//   configuration.reload()       the area reads the configuration again, drawing nothing, after a
//                                screen saved with its own request (History's Put back), so the
//                                next save of any section is based on it; resolves to the read's
//                                answer ({ok, read} or {ok: false, report}, saving.js)
//   configuration.hold(work)     makes a screen's own save (History's), work() resolving to whether
//                                the screen still has something to show, or to its refusal, {kind,
//                                what, todo}, told as refused() is: a screen left meanwhile is
//                                kept until it is answered, as after configuration.save

//
// Sections made from the configuration (unit 3A, for stage 3): one section for each filament of the
// configuration shown, listed alphabetically under "Filaments". A provider is {id, sections(read)}, where
// `read` is the area's configuration as last read (configuration.current(), null before the first
// read) and sections(read) gives the sections it lists now, each of the shape above. The registry
// lists a provider's sections at its place in the order registered.
//
// The sections and screens of stage 3, named here so that each unit reaches another's screens by
// these names alone (host.open(section, screen, params)):
//   Printers                 'printers' (stage 2), its screens unit 2W2's and For download's
//   a filament               filamentSectionId(<the filament's id>), made by the provider
//                            'filaments' (unit 3W1's filaments/filament-sections.js), its screens:
//                              'filament'          the section's own screen: its profiles' rows, Add
//                                                  a profile's row, then "This filament" (3W1)
//                              'profile'           a profile's screen, params {profile} (3W3)
//                              'add_profile'       Add a profile (3W3)
//                              'profile_advanced'  a profile's advanced settings, params {profile} (3W3)
//   Add a filament           'add_filament', screen 'search' (3W1)
//   History                  'history', screen 'entries' (3W4)
//   Import from …            'slicer_import', screen 'presets' (src/config/slicer-import/)
export const STAGE_3_SECTIONS = Object.freeze({ filaments: 'filaments', addFilament: 'add_filament', slicerImport: 'slicer_import', history: 'history' });
export const SLICER_IMPORT_SCREENS = Object.freeze({ presets: 'presets' });
export const FILAMENT_SCREENS = Object.freeze({ section: 'filament', profile: 'profile', addProfile: 'add_profile', profileAdvanced: 'profile_advanced' });
export const ADD_FILAMENT_SCREENS = Object.freeze({ search: 'search' });
export const HISTORY_SCREENS = Object.freeze({ entries: 'entries' });
const FILAMENT_PREFIX = 'filament_';
// The section id of a filament, from its configuration id (1 to 16 characters of [a-z0-9]), and back.
export const filamentSectionId = (filamentId) => `${FILAMENT_PREFIX}${filamentId}`;
export const filamentIdOf = (sectionId) => (typeof sectionId === 'string' && sectionId.startsWith(FILAMENT_PREFIX) ? sectionId.slice(FILAMENT_PREFIX.length) : null);

const ID_RE = /^[a-z][a-z0-9_]*$/;
const HOST_METHODS = ['body', 'title', 'back', 'form', 'changed', 'confirm', 'open', 'tell', 'refused', 'during', 'groups'];
export { HOST_METHODS };

// Whether a section has the shape above; throws naming what is wrong.
export function checkSection(section) {
  if (!section || typeof section !== 'object') throw new Error('a section is an object');
  if (typeof section.id !== 'string' || !ID_RE.test(section.id)) throw new Error(`a section's id is a lower case letter, then lower case letters, figures and underscores: ${section.id}`);
  if (typeof section.label !== 'string' || !section.label.trim()) throw new Error(`the section ${section.id} has no label`);
  if (!section.screens || typeof section.screens !== 'object') throw new Error(`the section ${section.id} has no screens`);
  for (const [name, draw] of Object.entries(section.screens)) {
    if (typeof draw !== 'function') throw new Error(`the screen ${section.id}.${name} is not a function`);
  }
  if (typeof section.first !== 'string' || !(section.first in section.screens)) throw new Error(`the section ${section.id} opens on no screen of its own`);
  return section;
}

// createSectionRegistry(): the sections the area lists, in the order registered.
//   register(section)       adds it (checked); a second section or provider of one id throws
//   registerEach(provider)  adds a provider of sections made from the configuration (above)
//   sections(read)          every section, in order, a provider's as it makes them for `read`; a
//                           provider's section that is not of the shape above, or whose id another
//                           section holds, throws
//   section(id, read)       one section, or null
export function createSectionRegistry() {
  const entries = [];           // {section} or {provider}
  const idOf = (entry) => (entry.section ?? entry.provider).id;
  const add = (entry) => {
    if (entries.some((e) => idOf(e) === idOf(entry))) throw new Error(`a section ${idOf(entry)} is registered already`);
    entries.push(entry);
  };
  const sections = (read = null) => {
    const out = [];
    for (const entry of entries) {
      const made = entry.section ? [entry.section] : entry.provider.sections(read);
      for (const section of made) {
        checkSection(section);
        if (out.some((s) => s.id === section.id)) throw new Error(`two sections of the id ${section.id}`);
        out.push(section);
      }
    }
    return out;
  };
  return {
    register(section) {
      checkSection(section);
      add({ section });
      return section;
    },
    registerEach(provider) {
      if (!provider || typeof provider !== 'object' || typeof provider.id !== 'string' || !ID_RE.test(provider.id)) throw new Error('a provider of sections has an id of lower case letters, figures and underscores');
      if (typeof provider.sections !== 'function') throw new Error(`the provider ${provider.id} has no sections(read)`);
      add({ provider });
      return provider;
    },
    sections,
    section: (id, read = null) => sections(read).find((s) => s.id === id) ?? null,
  };
}
