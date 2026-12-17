// The configuration area (editing an Onshape group's configuration's details, "The configuration
// button and the area"): the view over the panel that the gear opens, listing the sections of the
// registry (sections.js) and drawing each screen in its host. A stub landed by the contracts unit,
// mounted by main.js: unit 2W1 builds the gear in place of the reload glyph, the frame and the
// host. Until then nothing is drawn and the page behaves as before.
//
// createConfigArea({root, registry, store, api, clock, storage, panel}):
//   open(section?, screen?, params?)  opens the area (on a section's screen when named)
//   close()                           closes it, through the form's guard
//   isOpen()                          whether it is open
export function createConfigArea(/* {root, registry, store, api, clock, storage, panel} */) {
  return {
    open() {},
    close() {},
    isOpen: () => false,
  };
}
