// Which help text the help overlay shows (the documentation's details, "Which help text"): pure, from
// the store's state alone. The current screen's key is worked out in this order:
//   1. the configuration area open (`configOpen`): `config:<section>/<screen>` from the store's
//      `configScreen`, every filament's section read as `filament`; before the area tells its
//      screen, its first section's first screen;
//   2. else advanced settings open (`advanced`): `advanced`;
//   3. else the step: `step:<step>`.
// The help text chosen is the one whose `screens` holds that key. A key no help text holds falls to
// the Printers list's inside the area, and to the step's outside it. A question, a conflict or a
// state of a screen keeps its screen's key, since none of them changes `configScreen`.
import { PRINTERS_SCREENS } from '../config/printers/section.js';
import { filamentIdOf } from '../config/sections.js';

const PRINTERS = 'printers';
const FILAMENT = 'filament';
const AREA_FIRST = `config:${PRINTERS}/${PRINTERS_SCREENS.list}`;

// The current screen's key.
export function screenKeyOf(state) {
  if (state.configOpen) {
    const at = state.configScreen;
    if (!at || typeof at.section !== 'string' || typeof at.screen !== 'string') return AREA_FIRST;
    const section = filamentIdOf(at.section) !== null ? FILAMENT : at.section;
    return `config:${section}/${at.screen}`;
  }
  if (state.advanced) return 'advanced';
  return `step:${state.step}`;
}

const holderOf = (texts, key) => {
  const id = Object.keys(texts).find((name) => texts[name].screens.includes(key));
  return id === undefined ? null : { id, text: texts[id] };
};

// screenHelpFor(state, texts): {id, text}, the help id and help text for the screen the user is on
// (`texts` being SCREEN_HELP_TEXTS, or a test's own), or null when not even the fall has one.
export function screenHelpFor(state, texts) {
  const key = screenKeyOf(state);
  return holderOf(texts, key) ?? holderOf(texts, state.configOpen ? AREA_FIRST : `step:${state.step}`);
}
