// The fixture's states.
export const PRINTER_STATES = new Set([
  'free', 'printing', 'offline', 'heating',
]);
const OF_BEFORE = { heating: 'printing' };
export const stateOf = (printer) => OF_BEFORE[printer.state] ?? printer.state;
