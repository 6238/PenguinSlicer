// What the Printers section's tests share: a catalog of printer types and nozzles, as
// catalog.printers of the table of settings in format 2, wider than the contract example's, and the
// page's state of an Onshape group with the contract's printers list.
import { example, printersExample } from './fakes/front_server.js';

export const PT = 480;
export const GROUP = example('wizard-front/me.json').groups[0].id;
export const LIST = printersExample('printers.json');

const row = (model, d, flow, offered = true) => ({ name: `${model} ${d} nozzle`, model, nozzle_diameter_mm: d, nozzle_flow: flow, offered });
export const CATALOG = [
  row('Bambu Lab H2S', 0.2, 'standard'), row('Bambu Lab H2S', 0.4, 'standard'), row('Bambu Lab H2S', 0.4, 'high_flow'),
  row('Bambu Lab H2S', 0.6, 'standard'), row('Bambu Lab H2S', 0.6, 'high_flow'), row('Bambu Lab H2S', 0.8, 'high_flow'),
  row('Bambu Lab P1S', 0.4, 'standard'), row('Bambu Lab P1S', 0.6, 'standard'),
  row('Bambu Lab A1', 0.4, 'standard'), row('Bambu Lab P1P', 0.4, 'standard', false),
  row('Bambu Lab P2S', 0.4, 'standard'),
];

export const byName = (name) => LIST.printers.find((p) => p.name === name);
export const connectorNamed = (name) => LIST.connectors.find((c) => c.name === name);

// The page's state for the section: the Onshape group, its printers list and the table's catalog.
export const stateOf = (clock, list = LIST) => ({
  group: GROUP,
  groups: example('wizard-front/me.json').groups,
  printers: { ...list, answeredAt: clock.now() },
  settingsTable: { catalog: { printers: CATALOG } },
});
