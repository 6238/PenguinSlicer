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
// What was typed, as it is sent: a password whole, since a space may be part of it.
export const asSent = (key, text) => (key === 'password' ? text : text.trim());

// The word that says whether a printer connector can add a Prusa: 'yes', 'restart', 'not_out',
// 'other_program' or 'not_known' (any word the page does not know), or null from a front server of
// before, which knows no kind of printer.
export function addsPrusa(connector) {
  const word = connector && connector.adds && typeof connector.adds === 'object' ? connector.adds.prusa : undefined;
  if (word === undefined) return null;
  return word === 'yes' || Object.hasOwn(P.CANNOT_ADD_PRUSA, word) ? word : 'not_known';
}

// lacksPrusa(texts, connector, word): what a user reads of a printer connector that lacks the
// ability, {text, link}. `texts` is CANNOT_ADD_PRUSA or CANNOT_USE_PRUSA; `connector` {name,
// connector_os}.
export function lacksPrusa(texts, connector, word) {
  const computer = P.COMPUTER_OF[connector.connector_os];
  const known = word === 'not_out' && !computer ? 'not_known' : word;
  const text = (texts[known] ?? texts.not_known)(connector.name, computer);
  if (known === 'restart') return { text, link: { text: HOW_TO_RESTART, href: DOCS_LINKS.connectorRestart } };
  if (known === 'other_program') return { text, link: { text: P.HOW_TO_RUN, href: DOCS_LINKS.connectorStart } };
  return { text, link: null };
}
