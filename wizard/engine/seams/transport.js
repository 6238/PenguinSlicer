// The transport seam (src/seams/transport.js's form), whose requests are messages to the front
// server. createTransport({ask}): `ask({method, path, headers, body})` resolves to {status, headers,
// body}, the body a Uint8Array.
//
// A progress stream is never opened. The transport answers it as the front server answers a user with
// too many, at which src/following.js asks for the latest progress report instead.
const VERSION = 'x-penguinslicer-version';
const NO_STREAMS = {
  code: 'front.too_many_streams', message: 'PenguinSlicer already follows as many jobs as it can for you.',
  remedy: 'It asks for the progress instead.', retryable: true, detail: 'the engine opens no progress stream',
};

function aborted() {
  const error = new Error('The request was stopped.');
  error.name = 'AbortError';
  return error;
}

function answerOf({ status, headers, body }) {
  const text = () => new TextDecoder().decode(body);
  return {
    status,
    header: (name) => headers[name.toLowerCase()] ?? null,
    json: async () => JSON.parse(text()),
    text: async () => text(),
    bytes: async () => (body.byteLength === body.buffer.byteLength ? body.buffer : body.slice().buffer),
    chunks: async (onChunk) => { onChunk(text()); },
  };
}

export function createTransport({ ask }) {
  let version = null;          // the front server's, as its last answer gave it
  return {
    async send({ method, path, headers, body = null, signal = null }) {
      if (signal?.aborted) throw aborted();
      if (path.split('?')[0].endsWith('/events')) {
        return answerOf({ status: 429, headers: { [VERSION]: version ?? 'unknown' }, body: new TextEncoder().encode(JSON.stringify(NO_STREAMS)) });
      }
      const bytes = typeof body === 'string' ? new TextEncoder().encode(body) : body;
      const answer = await new Promise((resolve, reject) => {
        signal?.addEventListener('abort', () => reject(aborted()), { once: true });
        ask({ method, path, headers, body: bytes }).then(resolve, reject);
      });
      const lower = Object.fromEntries(Object.entries(answer.headers).map(([name, value]) => [name.toLowerCase(), value]));
      version = lower[VERSION] ?? version;
      return answerOf({ ...answer, headers: lower });
    },
  };
}
