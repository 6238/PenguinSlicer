// The kinds of printer (contracts/wizard-front-server.md, "Prusa printers"): Bambu Lab and Prusa. A
// printer without `kind` is a Bambu Lab printer, and so is every printer of a front server of before.
import { DOCS_LINKS } from './docs-links.js';
import { HOW_TO_RESTART } from './outage-sentences.js';
import * as P from './sentences/printers-sentences.js';

export const kindOf = (printer) => (printer && printer.kind === 'prusa' ? 'prusa' : 'bambu');

// The values a printer of each kind is added with, and changed by, in the order of the fields.
export const VALUE_KEYS = Object.freeze({
  bambu: Object.freeze(['serial', 'address', 'access_code']),
  prusa: Object.freeze(['address', 'username', 'password']),
});
// The models of Prusa a person can choose, as the relay names them, and the one PenguinSlicer had first: its
// PrusaLink runs on a Raspberry Pi beside it, and every other's is in the printer's own firmware.
export const FIRST_PRUSA = 'Prusa MK3S+';
export const PRUSA_MODELS = Object.freeze([
  FIRST_PRUSA, 'Prusa MK3.5', 'Prusa MK4', 'Prusa MK4S', 'Prusa MINI+', 'Prusa XL', 'Prusa CORE One', 'Prusa CORE One L',
]);
// A model as the menu of Prusa's models names it, without the maker.
export const modelOfPrusa = (model) => model.replace(/^Prusa /, '');
export const hasRaspberryPi = (model) => (model ?? FIRST_PRUSA) === FIRST_PRUSA;
// What was typed, as it is sent: a password whole, since a space may be part of it.
export const asSent = (key, text) => (key === 'password' ? text : text.trim());

// The word that says whether a printer connector can add a Prusa of that model: 'yes', 'restart', 'not_out',
// 'other_program' or 'not_known' (any word the page does not know), or null from a front server of
// before, which knows no kind of printer. One that knows the first Prusa alone says nothing of the others.
export function addsPrusa(connector, model = FIRST_PRUSA) {
  const adds = connector && connector.adds && typeof connector.adds === 'object' ? connector.adds : {};
  if (adds.prusa === undefined) return null;
  const word = hasRaspberryPi(model) ? adds.prusa : adds.prusa_models;
  return word === 'yes' || Object.hasOwn(P.CANNOT_ADD_PRUSA, word) ? word : 'not_known';
}

// lacksPrusa(texts, connector, word, model): what a user reads of a printer connector that lacks the
// ability, {text, link}. `texts` is CANNOT_ADD_PRUSA or CANNOT_USE_PRUSA; `connector` {name,
// connector_os}; `model` null while none is chosen: a Prusa printer, as for the first.
export function lacksPrusa(texts, connector, word, model) {
  const computer = P.COMPUTER_OF[connector.connector_os];
  const known = word === 'not_out' && !computer ? 'not_known' : word;
  const what = hasRaspberryPi(model) ? 'Prusa printer' : model;
  const text = (texts[known] ?? texts.not_known)(connector.name, what, computer);
  if (known === 'restart') return { text, link: { text: HOW_TO_RESTART, href: DOCS_LINKS.connectorRestart } };
  if (known === 'other_program') return { text, link: { text: P.HOW_TO_RUN, href: DOCS_LINKS.connectorStart } };
  return { text, link: null };
}
