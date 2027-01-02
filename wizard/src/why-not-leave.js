import { configurationComing } from './configurations.js';
import { MAX_INSTANCES } from './geometry/constants.js';
import { CHECKING_HELD } from './layout-sentences.js';
import { INSTANCES_HELD } from './sentences.js';
import { CONFIGURATION_COMING_HELD } from './sentences/settings-sentences.js';

// Why a step cannot be left, in the words of the panel line after "<Step> first: ", or null.
// The steps' own rules come with their steps; these are the ones the panel knows already.
export function whyNotLeave(step, state) {
  const { plate } = state;
  if (step === 'parts') {
    // a part still arriving never holds Next; its instances will join the plate
    const arriving = plate.arriving ?? 0;
    if (plate.parts === 0 && arriving === 0) return 'add a part.';
    if (plate.instances + (plate.arrivingInstances ?? 0) > MAX_INSTANCES) return INSTANCES_HELD(MAX_INSTANCES);
  }
  // another printer's filaments and profiles on their way: the Settings step waits for them
  if (step === 'settings' && configurationComing(state)) return CONFIGURATION_COMING_HELD;
  // the Settings step's word that the parts cannot be sliced for the printer (unit 2W3,
  // settings-step.js): a change refused for the printer type and nozzle, or no filament that fits
  if (step === 'settings' && state.settingsHeld) return state.settingsHeld;
  if (step === 'layout') {
    if (plate.instances === 0) return 'there are no instances.';
    if (state.layoutChecking) return CHECKING_HELD;
    if (state.layoutProblem) return state.layoutProblem;
  }
  if (step === 'preview' && !state.sliced) return 'the plate is not sliced yet.';
  return null;
}
