// The two identifiers the Printers section makes (several printers' details, "The Printers
// section"), each from the browser's cryptographic generator:
//   additionId()  an addition's id, made at the press of Add printer and sent with every repeat:
//                 `c` and 16 lowercase hexadecimal digits
//   saveId()      a printer form's save identifier, made once for each press of Save: 20
//                 characters of [a-z0-9], the editing design's form
// `fill` stands for crypto.getRandomValues in the tests.
const HEX = '0123456789abcdef';
const SAVE_ALPHABET = 'abcdefghijklmnopqrstuvwxyz0123456789';

const browserFill = (array) => globalThis.crypto.getRandomValues(array);

// `length` characters of `alphabet`, each from one random byte, a byte past the largest multiple
// of the alphabet's length drawn again so that every character is equally likely.
function token(alphabet, length, fill) {
  const limit = 256 - (256 % alphabet.length);
  let out = '';
  while (out.length < length) {
    for (const byte of fill(new Uint8Array(length))) {
      if (byte < limit && out.length < length) out += alphabet[byte % alphabet.length];
    }
  }
  return out;
}

export const ADDITION_ID_RE = /^c[0-9a-f]{16}$/;
export const SAVE_ID_RE = /^[a-z0-9]{20}$/;

export const additionId = (fill = browserFill) => `c${token(HEX, 16, fill)}`;
export const saveId = (fill = browserFill) => token(SAVE_ALPHABET, 20, fill);
