// The small XML reader of a 3MF's files: elements, attributes, text, the five built-in entities and
// character references. The text comes from outside, so it holds to what those files need: a document
// type declaration is refused, and with it every entity of the file's own.
//
//   readXml(text, {open, close})   calls open(name, attribute) at each element's start and
//                                  close(name, text) at its end, `text` being what stands in it directly.
//                                  `name` is without its prefix, and attribute(name) gives the value
//                                  of the attribute of that name, whatever its prefix, or undefined.
//                                  Throws XmlFault for a text that is no XML it reads
export class XmlFault extends Error {}

const DEPTH_MAX = 100;
const ENTITIES = { lt: '<', gt: '>', amp: '&', quot: '"', apos: "'" };
const NAME = /[^\s/>=]+/y;
const ATTRIBUTE = /\s+([^\s/>=]+)\s*=\s*(?:"([^"<]*)"|'([^'<]*)')/y;
const TAG_END = /\s*(\/?)>/y;

const local = (name) => name.slice(name.indexOf(':') + 1);

function plain(text) {
  if (!text.includes('&')) return text;
  return text.replace(/&([^;&]*);|&/g, (_, entity) => {
    if (entity !== undefined && Object.hasOwn(ENTITIES, entity)) return ENTITIES[entity];
    const number = /^#(?:x([0-9a-f]{1,6})|([0-9]{1,7}))$/i.exec(entity ?? '');
    const code = number ? parseInt(number[1] ?? number[2], number[1] ? 16 : 10) : Infinity;
    if (!(code > 0 && code <= 0x10ffff)) throw new XmlFault('an entity that is not known');
    return String.fromCodePoint(code);
  });
}

export function readXml(text, { open = () => {}, close = () => {} }) {
  const inside = [];       // the elements open now: [{name, whole, text}]
  let began = false;
  let at = 0;
  const past = (mark, from) => {
    const found = text.indexOf(mark, from);
    if (found < 0) throw new XmlFault(`no ${mark}`);
    return found + mark.length;
  };
  const say = (words) => { if (inside.length) inside[inside.length - 1].text += words; else if (words.trim().replace('\ufeff', '')) throw new XmlFault('text outside the elements'); };
  for (;;) {
    const next = text.indexOf('<', at);
    if (next < 0) { say(text.slice(at)); break; }
    if (next > at) say(plain(text.slice(at, next)));
    const second = text[next + 1];
    if (second === '?') { at = past('?>', next); continue; }
    if (second === '!') {
      if (text.startsWith('<!--', next)) { at = past('-->', next + 4); continue; }
      if (!text.startsWith('<![CDATA[', next)) throw new XmlFault('a document type declaration');
      at = past(']]>', next);
      say(text.slice(next + 9, at - 3));
      continue;
    }
    if (second === '/') {
      at = past('>', next);
      const top = inside.pop();
      if (!top || top.whole !== text.slice(next + 2, at - 1).trimEnd()) throw new XmlFault('an element that is not closed');
      close(top.name, top.text);
      continue;
    }
    NAME.lastIndex = next + 1;
    const [whole] = NAME.exec(text) ?? [];
    if (!whole || (began && !inside.length)) throw new XmlFault('no one element around the others');
    began = true;
    at = NAME.lastIndex;
    const attributes = [];
    for (;;) {
      ATTRIBUTE.lastIndex = at;
      const found = ATTRIBUTE.exec(text);
      if (!found) break;
      attributes.push(found);
      at = ATTRIBUTE.lastIndex;
    }
    TAG_END.lastIndex = at;
    const end = TAG_END.exec(text);
    if (!end) throw new XmlFault('an element that does not end');
    at = TAG_END.lastIndex;
    const name = local(whole);
    open(name, (wanted) => {
      const found = attributes.find((a) => local(a[1]) === wanted);
      return found && plain(found[2] ?? found[3]);
    });
    if (end[1]) close(name, '');
    else if (inside.push({ name, whole, text: '' }) > DEPTH_MAX) throw new XmlFault('elements too deep in each other');
  }
  if (!began || inside.length) throw new XmlFault('the text ends too early');
}
