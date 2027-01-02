// The printer-status icon and the printer details for several printers (several printers' details,
// "The printer-status icon"), as plain data panel/printer-icon.js draws, from the printers list
// (GET /api/printers, state.js's `printers`). The icon and the details count the supported printers
// only (printer-choice.js's `supported`, against the catalog's printers); a supported printer whose
// nozzle is not known counts among them and is never free. Each printer's word, dot and sentence
// are the built icon's (printer-model.js's stateIcon).
import { byConfiguration, severalConfigurations } from './configurations.js';
import { badgeOf } from './last-ending.js';
import * as O from './outage-sentences.js';
import { NEWS_WINDOW_MS } from './page-constants.js';
import { choiceStateOf, isConnected, supported } from './printer-choice.js';
import { hoursMinutes, isPrinter, stateIcon, stateOf } from './printer-model.js';
import * as T from './printer-sentences.js';
import { nozzleWords } from './plate-target.js';
import * as S from './sentences/send-sentences.js';
import * as W from './sentences/settings-sentences.js';
import { named } from './with-claude.js';

const folded = (name) => String(name ?? '').normalize('NFKC').toLowerCase();

// The supported printers of a list, by name after case folding, then by id.
export const supportedOf = (printers, catalog) => (Array.isArray(printers) ? printers : [])
  .filter((p) => isPrinter(p) && p.state !== 'no_printer' && supported(p, catalog))
  .sort((a, b) => {
    const x = folded(a.name);
    const y = folded(b.name);
    if (x !== y) return x < y ? -1 : 1;
    return a.id < b.id ? -1 : (a.id > b.id ? 1 : 0);
  });

const OWN_STATES = new Set(['sending', 'starting', 'preparing', 'printing', 'waiting_for_person']);
const nozzleNotKnown = (p) => p.nozzle == null && stateOf(p) === 'free';
const ended = (s) => (/[.!?]$/.test(s) ? s : `${s}.`);
const known = (v) => v !== null && v !== undefined;

// One printer's word, dot and sentence: the built icon's, but "Nozzle not known", grey, while its
// nozzle is not known and it would read Free.
function wordOf(p, options) {
  if (nozzleNotKnown(p)) return { key: 'offline', text: W.PRINTER_ROW_NOZZLE_NOT_KNOWN, sentence: W.NOZZLE_NOT_REPORTED(p.name) };
  return stateIcon(p, options);
}

// severalIconOf(printers, catalog, {now, answeredAt, offsetMin, newsWindowMs, seen}): {key, text,
// sentence, badge, rule} of the icon from the printers list. No supported printer: No printer. One:
// its built icon (rule 0). Several, the first that holds: (1) a print of the user's own going on any
// printer, its word and dot (the one waiting for a person, else the latest sent); (2) "2 of 3 free",
// green; (3) "None free", blue (key `busy`), or amber when a connected printer waits for a person;
// (4) "Not connected", grey. The badge is the first printer's whose last ending is news this user
// has not seen (last-ending.js's badgeOf). A screen reader hears the summary, one sentence for each
// printer that is not free, then the badge's news.
export function severalIconOf(printers, catalog, { now = 0, answeredAt = now, offsetMin, newsWindowMs = NEWS_WINDOW_MS, seen = () => false } = {}) {
  const list = supportedOf(printers, catalog);
  const options = { now, answeredAt, offsetMin };
  const badge = list.map((p) => badgeOf(p, { now, answeredAt, offsetMin, newsWindowMs, unpairedAt: null, seen })).find(Boolean) ?? null;
  const withBadge = (icon) => ({ ...icon, badge, sentence: badge ? `${ended(icon.sentence)} ${badge.sentence}` : icon.sentence });
  if (!list.length) return withBadge({ key: 'none', text: T.ICON.none, sentence: T.HEARD.noPrinter(), rule: 0 });
  if (list.length === 1) return withBadge({ ...wordOf(list[0], options), rule: 0 });
  const free = list.filter((p) => choiceStateOf(p) === 'free');
  const others = list.filter((p) => choiceStateOf(p) !== 'free').map((p) => ended(wordOf(p, options).sentence));
  const sentence = [S.HEARD_FREE_OF(free.length, list.length), ...others].join(' ');
  const own = list.filter((p) => p.current && p.current.sender && p.current.sender.you === true && OWN_STATES.has(stateOf(p)));
  if (own.length) {
    const sentAt = (p) => (typeof p.current.sent_at === 'string' ? Date.parse(p.current.sent_at) || 0 : 0);
    const shown = own.find((p) => stateOf(p) === 'waiting_for_person') ?? [...own].sort((a, b) => sentAt(b) - sentAt(a))[0];
    const { key, text } = stateIcon(shown, options);
    return withBadge({ key, text, sentence, rule: 1 });
  }
  if (free.length) return withBadge({ key: 'idle', text: S.ICON_FREE_OF(free.length, list.length), sentence, rule: 2 });
  const connected = list.filter((p) => isConnected(p));
  if (connected.length) {
    return withBadge({ key: connected.some((p) => stateOf(p) === 'waiting_for_person') ? 'waiting' : 'busy', text: S.ICON_NONE_FREE, sentence, rule: 3 });
  }
  return withBadge({ key: 'offline', text: O.NOT_CONNECTED, sentence, rule: 4 });
}

// printerRowsOf(printers, catalog, options): the printer details' rows, one for each supported
// printer by name, {id, name, key, word, line, badge}: its dot and word, one line (who sent the print
// going and the time left, else its printer connector), and the kind of its last ending's badge. With
// several `configurations` a row {heading}, the configuration's name, stands over its printers.
export function printerRowsOf(printers, catalog, { now = 0, answeredAt = now, offsetMin, newsWindowMs = NEWS_WINDOW_MS, seen = () => false, configurations = [] } = {}) {
  const shown = supportedOf(printers, catalog);
  const rowOf = (p) => {
    const { key, text } = wordOf(p, { now, answeredAt, offsetMin });
    const c = p.current;
    let line = p.printer_connector ? S.ROW_CONNECTOR(p.printer_connector.name) : null;
    const who = c && c.sender ? named(T.WHO(c.sender.name, c.sender.you), c.sender) : null;
    if (who && known(c.remaining_min)) line = S.ROW_LEFT(who, hoursMinutes(c.remaining_min));
    else if (who) line = who;
    const badge = badgeOf(p, { now, answeredAt, offsetMin, newsWindowMs, unpairedAt: null, seen });
    return { id: p.id, name: p.name, key, word: text, line, badge: badge ? badge.kind : null };
  };
  if (!severalConfigurations(configurations)) return shown.map(rowOf);
  return byConfiguration(configurations, shown).flatMap(({ name, items }) => [{ heading: name }, ...items.map(rowOf)]);
}

// printerSubOf(printer): the second line of one printer's details, "Bambu Lab H2S with a 0.6 mm High
// Flow nozzle · Printer connector: Shop · Serial number ending 7Q2X", in place of the built serial
// number's end and address; the nozzle left out while not known, the serial number's end while null.
export function printerSubOf(p) {
  return S.DETAILS_SUB(p.model ?? '', p.nozzle ? nozzleWords(p.nozzle) : null, p.printer_connector ? p.printer_connector.name : '', p.serial_end ?? null);
}
