// The camera view's sentences (panel/camera-view.js, camera.js), part of the page's text table
// (../sentences.js re-exports every export here). What the printer or its printer connector could
// not do is said by the error report the page was answered; only what the page itself found is here.
export const CAMERA_SHOW = 'Show the camera';
export const CAMERA_TAKING = 'Taking a picture…';
export const CAMERA_TAKE_NEW = 'Take a new picture';
export const CAMERA_CLOSE = 'Close the camera';
export const CAMERA_TAKEN = (time) => `Taken at ${time}`;
// (from a minute old: how old, "2 min" or "1 h 5 min")
export const CAMERA_TAKEN_AGO = (time, age) => `Taken at ${time}, ${age} ago`;
export const CAMERA_LOOK = 'Look at the whole picture. Thin or clear plastic may not show.';
export const CAMERA_LIGHT_OFF = 'The printer\'s light is off, so the picture may be dark.';
export const CAMERA_PICTURE_OF = (printer) => `Camera picture of ${printer}`;
// A picture that arrived and cannot be shown, as {message, remedy}, an error report's two sentences:
// by the browser, in a format this page does not know, and one the browser could not read.
export const CAMERA_NOT_THIS_BROWSER = { message: 'This browser cannot show the picture.', remedy: 'Try Chrome.' };
export const CAMERA_NOT_THIS_FORMAT = { message: 'The camera of this printer sends pictures PenguinSlicer cannot show yet.', remedy: 'Check the printer in person.' };
export const CAMERA_DAMAGED = { message: 'The picture arrived damaged.', remedy: 'Try again.' };
export const CAMERA_NOT_FETCHED = { message: 'The picture did not reach this page.', remedy: 'Try again.' };
