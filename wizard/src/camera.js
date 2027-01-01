// Asking for one camera picture of a printer (wizard/README-details.md, "The camera view";
// contracts/wizard-front-server.md, "A camera picture"): ask, fetch it once it is taken, and make it
// showable. Used by the camera view (panel/camera-view.js) and by whatever else shows a picture of a
// printer. Nothing is asked until it is called, and the page keeps no picture of its own.
import { NOT_SHOWN } from './picture-decoding.js';
import { hoursMinutes } from './printer-model.js';
import { timeWithSeconds } from './time-words.js';
import { CAMERA_DAMAGED, CAMERA_NOT_FETCHED, CAMERA_NOT_THIS_BROWSER, CAMERA_NOT_THIS_FORMAT, CAMERA_TAKEN, CAMERA_TAKEN_AGO } from './sentences/camera-sentences.js';

const NOT_SHOWN_SAYS = {
  [NOT_SHOWN.browser]: CAMERA_NOT_THIS_BROWSER,
  [NOT_SHOWN.format]: CAMERA_NOT_THIS_FORMAT,
  [NOT_SHOWN.damaged]: CAMERA_DAMAGED,
};
// the id is gone: fetched before, or the front server restarted while the picture was taken
const PICTURE_UNKNOWN = 'delivery.picture_unknown';

// Whether the page offers a printer's camera: its printer object names one. A printer object without
// the field, from a front server of before, names none. A camera that cannot give a picture now
// (`can_ask` false) is offered all the same, and the answer to the ask says why: what the printer
// object says may be some seconds old, and the user may have just put it right.
export const hasCamera = (printer) => Boolean(printer && typeof printer.id === 'string' && printer.camera && typeof printer.camera === 'object');

export const MINUTE_MS = 60_000;

// The line of when a picture was taken: from a minute old, how old it is.
export function takenLine(takenAt, now, offsetMin) {
  const time = timeWithSeconds(takenAt, offsetMin);
  const minutes = Math.floor((now - takenAt) / MINUTE_MS);
  return minutes >= 1 ? CAMERA_TAKEN_AGO(time, hoursMinutes(minutes)) : CAMERA_TAKEN(time);
}

// createCamera({api, clock, decoder, notShown, configurationFor}): `configurationFor(printerId)` the
// configuration the printer is in, which its requests name (the one in use when it gives none).
//   takePicture(printerId, {signal}) resolves to
//     {ok: true, id, url, takenAt, light}: the picture's id, an address the browser has already
//       decoded as an image, so an <img> given it shows the picture, when it was taken in the page's own milliseconds, and `light` (`as_it_was`, `turned_on` or `off`); or
//     {ok: false, report: {message, remedy}}, with no id: a picture that arrived and cannot be shown
//       is one of these, so an id is never held for a picture nobody could see. It never throws.
//   notShown({printer, picture, reason}) is told a picture that arrived and could not be shown.
export function createCamera({ api, clock, decoder, notShown = () => {}, configurationFor = () => undefined }) {
  async function fetchPicture(printerId, signal) {
    const path = `/api/printer/printers/${encodeURIComponent(printerId)}/pictures`;
    const group = configurationFor(printerId);
    const asked = await api.post(path, { signal, group });
    if (!asked.ok) return asked;
    for (;;) {
      const got = await api.get(`${path}/${encodeURIComponent(asked.body.picture)}`, { signal, group });
      // 202: still being taken; the front server held the request, so it is asked again at once
      if (!got.ok || got.status !== 202) return got;
    }
  }

  return {
    async takePicture(printerId, { signal = null } = {}) {
      let got = await fetchPicture(printerId, signal);
      if (!got.ok && got.report && got.report.code === PICTURE_UNKNOWN) got = await fetchPicture(printerId, signal);
      if (!got.ok) return { ok: false, report: got.report ?? CAMERA_NOT_FETCHED };
      const { picture, format, data, age_s: age, light } = got.body;
      const takenAt = clock.now() - Math.max(0, Number(age) || 0) * 1000;
      const shown = await decoder.showable({ format, data });
      if (shown.reason) {
        notShown({ printer: printerId, picture, reason: shown.reason });
        return { ok: false, report: NOT_SHOWN_SAYS[shown.reason] };
      }
      return { ok: true, id: picture, url: shown.url, takenAt, light: light ?? null };
    },
  };
}
