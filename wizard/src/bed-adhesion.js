// Bed adhesion, a brim or a raft (wizard/README-details.md, "Bed adhesion"): what the Settings
// step's menu shows for a plate's settings, what choosing Raft writes, and how far a raft lifts
// an instance off the plate. Every function takes `value(name)`, the value of a setting of
// Orca's the plate will be sliced with, or undefined where none is known.

// The menu's entries by the value of Orca's `brim_type` they write, and `raft`, no value of
// Orca's: a raft is `raft_layers` above 0, and Orca then draws no brim whatever `brim_type` says.
export const RAFT = 'raft';
export const RAFT_LAYERS = '3';           // one layer on the plate and two under the part
export const RAFT_GAP = 'raft_contact_distance';
export const TREE_TIP = 'tree_support_tip_diameter';

const number = (v) => (typeof v === 'string' && v.trim() !== '' && Number.isFinite(Number(v)) ? Number(v) : null);

export const hasRaft = (value) => (number(value('raft_layers')) ?? 0) > 0;
// What the menu shows: a raft of any number of layers, else the kind of brim.
export const adhesionOf = (value) => (hasRaft(value) ? RAFT : value('brim_type'));

// The width a tree support's tip needs, when it is narrower than one line of support: Orca then
// refuses the plate, a raft's or supports' alike (the 0.8 mm nozzles'). Null when it is not.
export function tipNeeded(value) {
  const tip = number(value(TREE_TIP));
  const line = number(value('support_line_width'));
  return tip !== null && line !== null && tip < line ? value('support_line_width') : null;
}

// Orca's own value of each setting a raft's height is worked out from, where none is known.
const DEFAULTS = { [RAFT_GAP]: 0.1, support_top_z_distance: 0.2, initial_layer_print_height: 0.2, layer_height: 0.2 };
const RAFT_LAYER_OF_NOZZLE = 0.75;        // a raft layer is at least this share of the nozzle's diameter tall

// How far a raft lifts an instance off the plate, in mm, 0 with no raft: the slice service's rule
// (slice/README-details.md, "Rafts"), held to it by the shared plates `height-raft-*`.
export function raftLift(value, nozzleMm) {
  if (!hasRaft(value)) return 0;
  const mm = (name) => number(value(name)) ?? DEFAULTS[name];
  const layers = number(value('raft_layers'));
  const gap = mm('support_top_z_distance') > 0 ? mm(RAFT_GAP) : 0;
  return mm('initial_layer_print_height') + (layers - 1) * Math.max(mm('layer_height'), RAFT_LAYER_OF_NOZZLE * nozzleMm) + gap;
}
