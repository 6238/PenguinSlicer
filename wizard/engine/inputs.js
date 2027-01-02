// A tool's input held to its inputSchema, before the tool runs: what Claude sends need not fit it.
// Of JSON Schema it knows what the tools' schemas use; tests/engine/tool-list.test.js fails for a
// schema that uses anything else.
const KNOWN = new Set(['type', 'properties', 'required', 'additionalProperties', 'items', 'enum', 'const', 'anyOf', 'oneOf',
  'minimum', 'maximum', 'exclusiveMinimum', 'exclusiveMaximum', 'multipleOf', 'minLength', 'maxLength', 'pattern', 'minItems', 'maxItems', 'uniqueItems']);
const SAID = new Set(['description', 'title', 'default', 'examples', '$schema', 'x-mcp-file', 'format']);

const isObject = (v) => v !== null && typeof v === 'object' && !Array.isArray(v);
const TYPES = {
  object: [isObject, 'an object'], array: [Array.isArray, 'a list'], string: [(v) => typeof v === 'string', 'text'],
  number: [(v) => typeof v === 'number' && Number.isFinite(v), 'a number'], integer: [(v) => Number.isInteger(v), 'a whole number'],
  boolean: [(v) => typeof v === 'boolean', 'true or false'], null: [(v) => v === null, 'null'],
};
const listed = (values) => values.map((v) => (typeof v === 'string' ? v : JSON.stringify(v))).join(', ');

// The first fault of `value`, {where, why}, or null. `where` names the input as Claude wrote it:
// "changes[0].quantity".
export function inputFault(schema, value, where = '') {
  const fault = (why) => ({ where: where || 'of the tool', why });
  if (schema.const !== undefined && value !== schema.const) return fault(`must be ${listed([schema.const])}`);
  if (schema.enum && !schema.enum.includes(value)) return fault(`must be one of ${listed(schema.enum)}`);
  const types = schema.type === undefined ? [] : [schema.type].flat();
  if (types.length && !types.some((type) => TYPES[type][0](value))) return fault(`must be ${types.map((type) => TYPES[type][1]).join(' or ')}`);
  const choices = schema.anyOf ?? schema.oneOf;
  if (choices) {
    const faults = choices.map((choice) => inputFault(choice, value, where));
    if (faults.every(Boolean)) return faults[0];
  }
  if (typeof value === 'number') {
    if (value < schema.minimum) return fault(`must be at least ${schema.minimum}`);
    if (value > schema.maximum) return fault(`must be at most ${schema.maximum}`);
    if (value <= schema.exclusiveMinimum) return fault(`must be more than ${schema.exclusiveMinimum}`);
    if (value >= schema.exclusiveMaximum) return fault(`must be less than ${schema.exclusiveMaximum}`);
    if (schema.multipleOf && !Number.isInteger(value / schema.multipleOf)) return fault(`must be a multiple of ${schema.multipleOf}`);
  }
  if (typeof value === 'string') {
    if (value.length < schema.minLength) return fault(schema.minLength === 1 ? 'must not be empty' : `must have at least ${schema.minLength} characters`);
    if (value.length > schema.maxLength) return fault(`must have at most ${schema.maxLength} characters`);
    if (schema.pattern && !new RegExp(schema.pattern, 'u').test(value)) return fault('has another form than the tool describes');
  }
  if (Array.isArray(value)) {
    if (value.length < schema.minItems) return fault(`must have at least ${schema.minItems} in its list`);
    if (value.length > schema.maxItems) return fault(`must have at most ${schema.maxItems} in its list`);
    if (schema.uniqueItems && new Set(value.map((v) => JSON.stringify(v))).size < value.length) return fault('must not name the same one twice');
    for (const [n, item] of value.entries()) {
      const found = schema.items ? inputFault(schema.items, item, `${where}[${n}]`) : null;
      if (found) return found;
    }
  }
  if (isObject(value)) {
    const inside = (name) => (where ? `${where}.${name}` : name);
    const properties = schema.properties ?? {};
    for (const name of schema.required ?? []) if (!Object.hasOwn(value, name)) return { where: inside(name), why: 'is missing' };
    for (const [name, one] of Object.entries(value)) {
      if (Object.hasOwn(properties, name)) {
        const found = inputFault(properties[name], one, inside(name));
        if (found) return found;
      } else if (schema.additionalProperties === false) return { where: inside(name), why: 'is not one that the tool takes' };
      else if (isObject(schema.additionalProperties)) {
        const found = inputFault(schema.additionalProperties, one, inside(name));
        if (found) return found;
      }
    }
  }
  return null;
}

// The words of a schema that inputFault() does not know, as "changes.items.if".
export function unknownWords(schema, where = '') {
  const inside = (name, of) => unknownWords(of, where ? `${where}.${name}` : name);
  return Object.entries(schema).flatMap(([word, value]) => {
    if (word === 'properties') return Object.entries(value).flatMap(([name, of]) => inside(name, of));
    if (word === 'items' || (word === 'additionalProperties' && isObject(value))) return inside(word, value);
    if (word === 'anyOf' || word === 'oneOf') return value.flatMap((of, n) => inside(`${word}[${n}]`, of));
    return KNOWN.has(word) || SAID.has(word) ? [] : [where ? `${where}.${word}` : word];
  });
}
