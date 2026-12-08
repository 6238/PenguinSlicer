// A time of day as anyone reads a clock ("11:25 am"), at `offsetMin` minutes behind UTC (the
// browser's own, `Date.getTimezoneOffset()`, unless a test gives one). Its own module, so that the
// printer's status (printer-model.js) and a printer that cannot be connected to (outage-model.js)
// both read it without importing each other.
export function timeOfDay(ms, offsetMin = new Date(ms).getTimezoneOffset()) {
  const d = new Date(ms - offsetMin * 60_000);
  const h = d.getUTCHours();
  return `${h % 12 || 12}:${String(d.getUTCMinutes()).padStart(2, '0')} ${h >= 12 ? 'pm' : 'am'}`;
}
