// The History's times (the editing design's "The history"): a moment with its day, "Tue Dec 15,
// 4:32 pm", which the line of a Put back and the question of a file always carry; a date alone,
// "Mon Dec 14", as PenguinSlicer's entries carry it; and the entry's day in Pacific time, as the
// front server names a configuration file. It imports only time-words.js, so that the text table's
// LINE_SENTENCE (src/sentences/config-sentences.js) and the History both read it.
import { timeOfDay } from '../../time-words.js';

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const DATE_ALONE = /^(\d{4})-(\d{2})-(\d{2})$/;

const dayOf = (d) => `${DAYS[d.getUTCDay()]} ${MONTHS[d.getUTCMonth()]} ${d.getUTCDate()}`;

// Whether `at` is a date alone ("2026-12-14"), as PenguinSlicer's entries carry it.
export const isDateAlone = (at) => typeof at === 'string' && DATE_ALONE.test(at);

// "Mon Dec 14", from a date alone.
export function dateWords(at) {
  const [, y, m, d] = DATE_ALONE.exec(at);
  return dayOf(new Date(Date.UTC(Number(y), Number(m) - 1, Number(d))));
}

// The moment `at` names in milliseconds, or null when it names none the page can read (the front
// server serves such an entry, sorted oldest).
export function momentOf(at) {
  const ms = typeof at === 'string' ? Date.parse(at) : NaN;
  return Number.isFinite(ms) ? ms : null;
}

// "Tue Dec 15, 4:32 pm", at `offsetMin` minutes behind UTC (the browser's own unless given); a date
// alone reads as its day; null for a time the page cannot read.
export function dayAndTime(at, offsetMin) {
  if (isDateAlone(at)) return dateWords(at);
  const ms = momentOf(at);
  if (ms === null) return null;
  const offset = offsetMin ?? new Date(ms).getTimezoneOffset();
  return `${dayOf(new Date(ms - offset * 60_000))}, ${timeOfDay(ms, offset)}`;
}

// The entry's day in Pacific time as YYYY-MM-DD, as the front server names the file; a date alone
// is its own; a time the page cannot read is the epoch's, as the front server takes it
// (configuration_history.moment and file_date).
const PACIFIC = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Los_Angeles', year: 'numeric', month: '2-digit', day: '2-digit' });
export function pacificDate(at) {
  if (isDateAlone(at)) return at;
  return PACIFIC.format(new Date(momentOf(at) ?? 0));
}
