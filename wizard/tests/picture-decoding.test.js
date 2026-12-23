// A camera picture's bytes made showable (src/picture-decoding.js) with a fake of the browser's
// decoder: what the page asks of the decoder, and what it says of each way a picture cannot be shown.
// That a real browser decodes the real bytes is tests_browser/test_camera_view.py's.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

import { codecOf, createPictureDecoder } from '../src/picture-decoding.js';
import { PICTURE_DECODE_S } from '../src/page-constants.js';
import { FakeClock, settle } from './fakes/clock.js';

const DRAWN = readFileSync(new URL('../../delivery/simulator/camera_picture.h264', import.meta.url));
const DATA = DRAWN.toString('base64');

// `decode(decoder)` is what the fake does with the one chunk: by default it gives one frame.
function setUp({ supported = true, decode = (d) => d.output(d.frame), image = async () => {}, width = 1680 } = {}) {
  const clock = new FakeClock();
  const seen = { configs: [], chunks: [], closed: 0, frames: 0, drawn: [], images: [] };
  class VideoDecoder {
    static async isConfigSupported(config) {
      if (supported === null) throw new TypeError('not a codec');
      return { supported, config };
    }
    constructor({ output, error }) { Object.assign(this, { output, error, state: 'unconfigured', frame: { displayWidth: 1680, displayHeight: 1080, close: () => { seen.frames += 1; } } }); }
    configure(config) { seen.configs.push(config); this.state = 'configured'; }
    decode(chunk) { seen.chunks.push(chunk); this.asked = decode(this); }
    flush() { return Promise.resolve(this.asked); }
    close() { this.state = 'closed'; seen.closed += 1; }
  }
  class EncodedVideoChunk { constructor(init) { Object.assign(this, init); } }
  // the browser's image: `image` is what its decode() does
  class Image {
    decode() { seen.images.push(this.src); this.naturalWidth = width; return image(); }
  }
  const document = {
    createElement: () => ({
      getContext: () => ({ drawImage: (...args) => seen.drawn.push(args.slice(1)) }),
      toDataURL: (type) => `data:${type};base64,DRAWN`,
    }),
  };
  return { clock, seen, env: { VideoDecoder, EncodedVideoChunk, Image, document } };
}

test('an H.264 picture is decoded once, as the stream names itself, and drawn whole', async () => {
  const { clock, seen, env } = setUp();
  const got = await createPictureDecoder({ clock, env }).showable({ format: 'h264', data: DATA });
  assert.deepEqual(got, { url: 'data:image/jpeg;base64,DRAWN' });
  assert.equal(codecOf(DRAWN), seen.configs[0].codec);
  assert.match(seen.configs[0].codec, /^avc1\.[0-9a-f]{6}$/);
  // no `description`: the bytes are an Annex B stream, its parameter sets in it
  assert.deepEqual(Object.keys(seen.configs[0]).sort(), ['codec', 'optimizeForLatency']);
  assert.equal(seen.chunks.length, 1);
  assert.equal(seen.chunks[0].type, 'key');
  assert.deepEqual(Buffer.from(seen.chunks[0].data), DRAWN);
  assert.deepEqual(seen.drawn, [[0, 0, 1680, 1080]]);
  assert.deepEqual(seen.images, [got.url]);
  // the frame and the decoder given back, and no timer left
  assert.deepEqual([seen.frames, seen.closed, clock.pending], [1, 1, 0]);
});

test('a JPEG picture is given as it is, once the browser has decoded it', async () => {
  const { clock, seen, env } = setUp();
  assert.deepEqual(await createPictureDecoder({ clock, env }).showable({ format: 'jpeg', data: '/9j/4AAQ' }), { url: 'data:image/jpeg;base64,/9j/4AAQ' });
  assert.equal(seen.configs.length, 0);
  assert.deepEqual(seen.images, ['data:image/jpeg;base64,/9j/4AAQ']);
});

test('why a picture cannot be shown: the browser, the format or the picture itself', async () => {
  const h264 = { format: 'h264', data: DATA };
  const rows = [
    ['a browser with no decoder', { env: {} }, h264, 'browser'],
    ['a browser whose decoder lacks H.264', { supported: false }, h264, 'browser'],
    ['a browser that knows no such codec', { supported: null }, h264, 'browser'],
    ['a format the page does not know', {}, { format: 'h265', data: DATA }, 'format'],
    ['no format at all', {}, {}, 'format'],
    ['no parameter sets', {}, { format: 'h264', data: 'AAAB' }, 'damaged'],
    ['not base64', {}, { format: 'h264', data: '%%%' }, 'damaged'],
    ['a JPEG that is not base64', {}, { format: 'jpeg', data: '"><b>' }, 'damaged'],
    ['a JPEG the browser cannot decode', { image: () => Promise.reject(new Error('EncodingError')) }, { format: 'jpeg', data: '/9j/4AAQ' }, 'damaged'],
    ['a JPEG with nothing in it to see', { width: 0 }, { format: 'jpeg', data: '/9j/4AAQ' }, 'damaged'],
    ['a drawn picture the browser cannot decode', { image: () => Promise.reject(new Error('EncodingError')) }, h264, 'damaged'],
    ['a decoder that refuses the picture', { decode: (d) => Promise.reject(new Error('bad')) }, h264, 'damaged'],
    ['a decoder that gives no frame', { decode: () => {} }, h264, 'damaged'],
  ];
  for (const [what, options, picture, reason] of rows) {
    const { clock, env } = setUp(options);
    assert.deepEqual(await createPictureDecoder({ clock, env: options.env ?? env }).showable(picture), { reason }, what);
    assert.equal(clock.pending, 0, what);
  }
});

test('no address is given before the browser has decoded it, and an image it never decodes is given up', async () => {
  const { clock, env } = setUp({ image: () => new Promise(() => {}) });
  let got = null;
  createPictureDecoder({ clock, env }).showable({ format: 'jpeg', data: '/9j/4AAQ' }).then((v) => { got = v; });
  await clock.advance(PICTURE_DECODE_S * 1000 - 1);
  assert.equal(got, null);
  await clock.advance(1);
  await settle();
  assert.deepEqual(got, { reason: 'damaged' });
});

test('a decoder that never answers is given up', async () => {
  const { clock, seen, env } = setUp({ decode: () => new Promise(() => {}) });
  let got = null;
  createPictureDecoder({ clock, env }).showable({ format: 'h264', data: DATA }).then((v) => { got = v; });
  await clock.advance(PICTURE_DECODE_S * 1000 - 1);
  assert.equal(got, null);
  await clock.advance(1);
  await settle();
  assert.deepEqual(got, { reason: 'damaged' });
  assert.equal(seen.closed, 1);
});
