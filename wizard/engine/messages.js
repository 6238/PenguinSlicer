// The messages between the front server and the plate engine (contracts/plate-engine.md), over the
// engine's standard input and output. Each is a 4-byte length, most significant byte first, a JSON
// head of that length in UTF-8, then the bytes that the head's `bytes` lists by length, in order.
// `bytes` is left out when there are none.
//
//   engine        ready    {tools, code}
//   front server  call     {call, tool, input, user, plate?, files?}
//                            user    {id, name, time_zone, configurations}
//                            plate   {stored, numbers, files}, the plate's document
//                            files   [{name, sha256}]; its bytes: one for each file
//   engine        request  {call, request, method, path, headers}; its bytes: the body, when there is one
//   front server  answer   {call, request, status, headers}; its bytes: the body, when there is one
//   engine        part     {call, request, sha256, units}: the bytes of a part of the call's plate.
//                            Answered by `answer`: 200 and the bytes, or an error report
//   engine        done     {call, structured, pictures, plate?, wait?, error?}
//                            pictures [{mime_type}] or, straight from a printer's camera, [{format}]
//                            plate    {document, new_parts [{sha256, units}]}, only when it changed
//                            wait     {for, id, seen}
//                            error    {code, message, remedy, fix?, found?}, `structured` then null.
//                                     For a fault of the engine's own: {code: 'claude.unexpected',
//                                     detail}, whose words and incident id are the front server's
//                            its bytes: each picture's, then each new part's
//   front server  end      {call}: give up the call. Nothing more is said of it
//
// A call's requests and parts share one count, so `request` names one question of the call.
const LENGTH_BYTES = 4;

const viewOf = (bytes) => (bytes instanceof ArrayBuffer ? new Uint8Array(bytes) : new Uint8Array(bytes.buffer, bytes.byteOffset, bytes.byteLength));

// A message as the pieces to write, one after another.
export function encode(head, bodies = []) {
  const views = bodies.map(viewOf);
  const json = Buffer.from(JSON.stringify(views.length ? { ...head, bytes: views.map((v) => v.byteLength) } : head));
  const length = Buffer.alloc(LENGTH_BYTES);
  length.writeUInt32BE(json.byteLength);
  return [length, json, ...views];
}

// createDecoder(onMessage): push(chunk) takes what arrives, in pieces split anywhere, and tells
// onMessage(head, bodies) of each whole message, `bodies` its bytes as Uint8Arrays of their own.
export function createDecoder(onMessage) {
  const chunks = [];
  let held = 0;
  let head = null;
  let need = LENGTH_BYTES;
  let reading = 'length';

  // The next `length` bytes, in a buffer of their own.
  function take(length) {
    const into = new Uint8Array(length);
    let at = 0;
    while (at < length) {
      const first = chunks[0];
      const part = first.subarray(0, length - at);
      into.set(part, at);
      at += part.byteLength;
      if (part.byteLength === first.byteLength) chunks.shift();
      else chunks[0] = first.subarray(part.byteLength);
    }
    held -= length;
    return into;
  }

  return {
    push(chunk) {
      if (!chunk.byteLength) return;
      chunks.push(viewOf(chunk));
      held += chunk.byteLength;
      while (held >= need) {
        if (reading === 'length') {
          need = new DataView(take(LENGTH_BYTES).buffer).getUint32(0);
          reading = 'head';
        } else if (reading === 'head') {
          head = JSON.parse(new TextDecoder().decode(take(need)));
          need = (head.bytes ?? []).reduce((sum, n) => sum + n, 0);
          reading = 'bytes';
        } else {
          const { bytes = [], ...rest } = head;
          const bodies = bytes.map(take);
          need = LENGTH_BYTES;
          reading = 'length';
          onMessage(rest, bodies);
        }
      }
    },
  };
}
