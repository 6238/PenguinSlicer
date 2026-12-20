// A name or text a user types for a filament or a profile (a filament's Name, a profile's Name and
// What it is for, Add a profile, the Save as profile dialog), one rule for each screen:
//
//   cleanTyped(text)    the text without control characters and without invisible ones (format
//                       characters such as a zero-width space or a direction mark, line and paragraph
//                       separators, lone surrogates), so that two names never differ by what nobody
//                       sees; dropped as typed, before the name is compared or saved
//   nameKey(name)       what two names are compared by: trimmed, in Unicode's compatibility form
//                       (NFKC: a full-width "ＰＥＴＧ" is "PETG") and case folded as near as the
//                       browser gives it. A letter of another script that looks the same (a Cyrillic
//                       "Р" beside a Latin "P") is another letter and is left as it is
//   nameLength(name)    its length in characters (code points), as the front server counts it
const NOT_TYPED = /[\p{Cc}\p{Cf}\p{Cs}\p{Zl}\p{Zp}]/gu;

export const cleanTyped = (text) => String(text ?? '').replace(NOT_TYPED, '');

export const nameKey = (name) => String(name ?? '').trim().normalize('NFKC').toUpperCase().toLowerCase();

export const nameLength = (name) => [...String(name ?? '')].length;
