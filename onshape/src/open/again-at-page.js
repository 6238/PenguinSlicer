// The time from which a sign-in works again once Onshape asked PenguinSlicer to wait, in the
// browser's own time zone, in place of the seconds the front server marked the sentence with.
import { SIGN_IN_AFTER } from './open-sentences.js';

const DAYS = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];
const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
const MINUTE = 60_000;

// "3:45 pm" on the day of `now`, "Sat 3:45 pm" within six days of it, else "Nov 28, 3:45 pm":
// the first whole minute at or after `ms`, so that it is never too early.
export function timeFrom(ms, now) {
  const at = new Date(Math.ceil(ms / MINUTE) * MINUTE);
  const hours = at.getHours();
  const clock = `${hours % 12 || 12}:${String(at.getMinutes()).padStart(2, '0')} ${hours >= 12 ? 'pm' : 'am'}`;
  const dayOf = (d) => Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86_400_000;
  const apart = dayOf(at) - dayOf(new Date(now));
  if (apart === 0) return clock;
  return apart <= 6 ? `${DAYS[at.getDay()]} ${clock}` : `${MONTHS[at.getMonth()]} ${at.getDate()}, ${clock}`;
}

// showAgainAt({doc, now}) writes the sentence and gives it, or null on a page with no wait.
export function showAgainAt({ doc, now = Date.now() }) {
  const line = doc.getElementById('again-at');
  const waitS = line ? Number(line.getAttribute('data-wait-s')) : 0;
  if (!(waitS > 0)) return null;
  line.textContent = SIGN_IN_AFTER(timeFrom(now + waitS * 1000, now));
  return line.textContent;
}
