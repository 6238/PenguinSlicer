// Units (wizard/README-details.md, "Units"): a part's size in its own units, rounded once from the
// exact millimetres in the unit shown, by this one function on every step, so that a part has one
// size everywhere; inches to three decimals ("2.000 × 2.000 × 0.188 in"), millimetres to 0.1 mm.
const MM_PER_INCH = 25.4;

export function formatSize(sizeMm, units) {
  if (units === 'in') return `${sizeMm.map((mm) => (mm / MM_PER_INCH).toFixed(3)).join(' × ')} in`;
  if (units === 'mm') return `${sizeMm.map((mm) => String(Number(mm.toFixed(1)))).join(' × ')} mm`;
  throw new Error(`units must be "mm" or "in", not ${JSON.stringify(units)}`);
}

// A file's size, by the one rule for every size a user reads (contracts/README.md, "Sizes a user
// reads"): under 1,024 bytes in bytes; else in kilobytes of 1,024 bytes, rounded up to a tenth;
// from 1,024 such kilobytes (as rounded) in megabytes of 1,048,576 bytes, rounded up to a tenth.
// The decimal is written only when it is not 0, thousands take a comma. Rounded up, never to the
// nearest, so a file over a limit never reads as the limit: the part's 7,864,320 bytes read
// "7.5 MB" and one byte more "7.6 MB"; the sliced file's 52,428,800 bytes read "50 MB".
const KB = 1_024;
const MB = 1_048_576;
const tenths = (t) => {
  const whole = Math.floor(t / 10).toLocaleString('en-US');
  return t % 10 ? `${whole}.${t % 10}` : whole;
};
export function fileSize(bytes) {
  if (!Number.isSafeInteger(bytes) || bytes < 0) throw new Error(`a size must be a whole number of bytes, not ${JSON.stringify(bytes)}`);
  if (bytes < KB) return `${bytes.toLocaleString('en-US')} byte${bytes === 1 ? '' : 's'}`;
  const k = Math.ceil((10 * bytes) / KB);
  if (k < 10 * KB) return `${tenths(k)} kB`;
  return `${tenths(Math.ceil((10 * bytes) / MB))} MB`;
}
