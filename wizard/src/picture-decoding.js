// A camera picture's bytes as an address an <img> can show (wizard/README-details.md, "The camera
// view"). `jpeg` is shown as it is. `h264` is one complete picture as an Annex B byte stream that
// begins with its parameter sets, decoded by the browser's own decoder (WebCodecs' VideoDecoder) and
// drawn once onto a canvas: no video library, and no video ever plays.
//
// That the H2S sends H.264 is believed: the relay names the format, so another one reaches the page
// as a name it does not know, which is said plainly.
import { PICTURE_DECODE_S } from './page-constants.js';

// Why a picture that arrived cannot be shown, the words the page's line camera_picture_not_shown carries.
export const NOT_SHOWN = Object.freeze({ browser: 'browser', format: 'format', damaged: 'damaged' });

export function bytesOf(base64) {
  const text = atob(base64);
  const bytes = new Uint8Array(text.length);
  for (let i = 0; i < text.length; i += 1) bytes[i] = text.charCodeAt(i);
  return bytes;
}

// The decoder's name for the stream, "avc1.640028": the profile, the constraints and the level, the
// three bytes after the first sequence parameter set's header (a unit of type 7 after a start code
// 00 00 01). null when there is none.
export function codecOf(bytes) {
  for (let i = 0; i + 6 < bytes.length; i += 1) {
    if (bytes[i] === 0 && bytes[i + 1] === 0 && bytes[i + 2] === 1 && (bytes[i + 3] & 0x1f) === 7) {
      return `avc1.${[...bytes.subarray(i + 4, i + 7)].map((b) => b.toString(16).padStart(2, '0')).join('')}`;
    }
  }
  return null;
}

// A decoded frame as a JPEG's address. A data address: it needs no release, and is gone with the
// element that shows it.
function drawnAddress(frame, doc) {
  const canvas = doc.createElement('canvas');
  canvas.width = frame.displayWidth;
  canvas.height = frame.displayHeight;
  canvas.getContext('2d').drawImage(frame, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL('image/jpeg', 0.92);
}

// createPictureDecoder({clock, env}): showable({format, data}) resolves to {url} or {reason}, one of
// NOT_SHOWN's; it never throws. `env` holds the browser's VideoDecoder, EncodedVideoChunk and document.
export function createPictureDecoder({ clock, env = globalThis }) {
  async function h264(bytes) {
    const codec = codecOf(bytes);
    if (!codec) return { reason: NOT_SHOWN.damaged };
    const { VideoDecoder, EncodedVideoChunk } = env;
    if (typeof VideoDecoder !== 'function' || typeof EncodedVideoChunk !== 'function') return { reason: NOT_SHOWN.browser };
    const config = { codec, optimizeForLatency: true };
    const support = await VideoDecoder.isConfigSupported(config).catch(() => null);
    if (!support || !support.supported) return { reason: NOT_SHOWN.browser };
    let url = null;
    let decoder = null;
    let timer = null;
    try {
      await new Promise((resolve, reject) => {
        decoder = new VideoDecoder({
          output: (frame) => {
            try { url = url ?? drawnAddress(frame, env.document); } catch (error) { reject(error); } finally { frame.close(); }
          },
          error: reject,
        });
        // a decoder that answers nothing at all
        timer = clock.after(PICTURE_DECODE_S * 1000, () => reject(new Error('no picture from the decoder')));
        decoder.configure(config);
        decoder.decode(new EncodedVideoChunk({ type: 'key', timestamp: 0, data: bytes }));
        decoder.flush().then(resolve, reject);
      });
    } catch {
      return { reason: NOT_SHOWN.damaged };
    } finally {
      if (timer !== null) clock.cancel(timer);
      if (decoder && decoder.state !== 'closed') decoder.close();
    }
    return url ? { url } : { reason: NOT_SHOWN.damaged };
  }

  return {
    async showable({ format, data }) {
      if (format !== 'h264' && format !== 'jpeg') return { reason: NOT_SHOWN.format };
      try {
        const bytes = bytesOf(data);
        return format === 'jpeg' ? { url: `data:image/jpeg;base64,${data}` } : await h264(bytes);
      } catch {
        return { reason: NOT_SHOWN.damaged };
      }
    },
  };
}
