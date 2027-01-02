// What PenguinSlicer says of a design file Claude sent: the parts it did not add, and what the file
// asks for and is not taken, beside the import's own sentences (import-sentences.js). Held to
// contracts/error-report.md, "Rules".

// ---- a part of the file that was not added
export const DESIGN_CUTS_AWAY = 'It has a piece that cuts away from it, which PenguinSlicer cannot make.';
export const DESIGN_NOT_TO_PRINT = 'The file says that it is not to be printed.';
export const DESIGN_NO_SHAPE = 'The file gives it no solid shape.';

// ---- what the file asks for and is not taken
export const DESIGN_NOT_TAKEN = {
  whole_plate: (labels) => `Not taken, because one part cannot have its own value: ${labels}.`,
  one_filament: (labels) => `Not taken, because parts printed together use one filament: ${labels}.`,
  ranges: (labels) => `Not taken, because PenguinSlicer uses one value from the bottom of a part to its top: ${labels}.`,
  shape: (labels) => `Not taken, because PenguinSlicer uses the same settings in the whole of a part: ${labels}.`,
};
export const DESIGN_SLOT = (n) => `Filament ${n}`;
export const DESIGN_PAINTED_FILAMENTS = 'Colors painted on the part';
export const DESIGN_PIECES = {
  modifier_part: 'Modifier', support_blocker: 'Support blocker', support_enforcer: 'Support enforcer',
  paint_supports: 'Painted supports', paint_seam: 'Painted seam',
};
