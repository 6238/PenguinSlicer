// The Onshape integration's sentences that a page writes itself (contracts/onshape-front-server.md,
// "The browser half and the wizard", "The Connect page"). They are the only sentences of the page
// that name Onshape. They live in the folder of the small scripts so that the Connect page's
// script can use them; the wizard takes them through onshape-sentences.js.

export const CLICK_A_PART = 'Click a part in Onshape.';
export const ARRIVING = 'Arriving from Onshape…';
// An arriving row whose pick is still being made after a few seconds, or retried.
export const WAITING = 'Still waiting for Onshape…';
export const NO_DOCUMENT = {
  message: 'PenguinSlicer was opened without a document.',
  remedy: 'Close this panel and open it from a Part Studio or an Assembly in Onshape.',
};
// The browser gave no small window when Connect was pressed.
export const WINDOW_BLOCKED = {
  message: 'Your browser blocked the sign-in window.',
  remedy: 'Allow pop-ups for Onshape in your browser and press Connect again.',
};
// The browser keeps PenguinSlicer's sign-in from a panel inside Onshape: before the page asks the
// browser for it, once the browser has refused, and where access was given but nobody is signed in.
export const ASK_FOR_ACCESS = {
  message: 'Your browser keeps this panel signed out.',
  remedy: 'Press Connect again, and press Allow if your browser asks.',
};
export const ACCESS_REFUSED = {
  message: 'Your browser does not let PenguinSlicer sign in inside Onshape.',
  remedy: 'Open PenguinSlicer in its own tab and upload your parts there. Or allow cookies from other sites for Onshape in your browser\'s settings, then open this panel again.',
};
export const NOT_SIGNED_IN_HERE = {
  message: 'You are not signed in to PenguinSlicer.',
  remedy: 'Press Connect again.',
};
// A pick whose three tries are spent, Onshape not answering: the part's name when the front
// server's report gave one.
export const NOT_ANSWERED = (name) => ({
  message: name
    ? `Onshape did not answer about ${name}, so it was not added.`
    : 'Onshape did not answer about the part you clicked, so it was not added.',
  remedy: 'Click the part again later.',
});
// Onshape asked PenguinSlicer to wait: counted down within a minute, else with the moment ("at 3:45
// pm", "on Sat 3:45 pm").
export const ONSHAPE_WAIT = (seconds) => (seconds > 0
  ? `Onshape asked PenguinSlicer to wait. PenguinSlicer asks again in ${seconds} s.`
  : 'Onshape asked PenguinSlicer to wait. PenguinSlicer asks again now.');
export const ONSHAPE_WAIT_UNTIL = (at) => `Onshape asked PenguinSlicer to wait. PenguinSlicer asks again by itself ${at}.`;
// The same at a sign-in, and for a pick given up after three tries: `time` as "3:45 pm" or "Sat 3:45 pm".
export const SIGN_IN_AFTER = (time) => `Sign in again after ${time}.`;
export const CLICK_AFTER = (time) => `Click the part again after ${time}.`;
// The Connect button, inside Onshape's panel, and the button of a failed trip, outside it.
export const CONNECT = 'Connect';
export const SIGN_IN_WITH_ONSHAPE = 'Sign in with Onshape';
// The Connect page could not ask who is signed in once the small window closed.
export const NO_ANSWER = {
  message: 'PenguinSlicer did not answer.',
  remedy: 'Wait a moment, then press Connect again.',
};
