// The Preview step's own sentences while a plate is submitted and sliced (wizard/README-details.md,
// "The slicing card", "No room to wait", "When a slice fails"): the states that are not failures,
// which the wizard puts into words from the figures it is sent, its buttons, and the page's own
// failures there. Every other failure is an error report whose sentences are shown as they are.

import { SERVICE_WORDS } from './service-words.js';

// The slicing card.
export const SLICING_GOES_ON = 'Slicing goes on if you step back; change the plate and it starts again.';
export const WAITING_AHEAD = (ahead) => `Waiting for the slicer: ${ahead} slice${ahead === 1 ? '' : 's'} ahead of yours.`;
export const WAITING = 'Waiting for the slicer';
// proposed in the details: the slice service is stopping, as at a deploy
export const RESTARTING = 'The slicer is restarting; your plate will start when it is back.';
// A part is still arriving: the plate is read once it has arrived (phase 2 review, item 22).
export const WAITING_PARTS = 'Waiting for your parts to arrive';
export const ELAPSED = 'elapsed';
export const WAITED = 'waited';
// Beside the time elapsed, only while no news comes: the card shows no time left and nothing of
// the seconds expected (phase 2 review, item 15).
export const NO_NEWS_SINCE = (time) => `no news since ${time}`;
export const LAST_HEARD = (stage) => `${stage} (last heard)`;
export const RECONNECTED = (time) => `Reconnected at ${time}. The slice kept running; the progress below is up to date.`;
// The slice started again by itself after its slice job was lost: what the user sees, never what
// stopped or started inside the service (phase 2 review, item 21).
export const SLICER_RESTARTED = 'This slice began again from the start.';

// Coming back (wizard/README.md, "Coming back to running work"): the notifications of a page that
// lost its state and finds its plate's slice still going, or finished; the mockup's words.
export const BACK_SLICING = 'Back where you were. Your plate was still slicing when you left; see below.';
export const BACK_SLICED = 'Back where you were. Your plate was sliced and ready to send when you left.';
// The key of those notifications.
export const BACK_NOTICE = 'back-where-you-were';

// No room to wait: the wizard's own line beside the slice service's sentences.
export const PLATE_UNCHANGED = 'Your plate is unchanged.';

// The buttons of a failed slice.
export const SUPPORTS_AND_SLICE = 'Turn on Supports and slice again';
export const SLICE_AGAIN = 'Slice again';
export const BACK_TO = { layout: 'Back to Layout', parts: 'Back to Parts', settings: 'Back to Settings' };
export const ORCA_SAYS = (sentence) => `Orca Slicer: ${sentence}`;

// On the Layout step, above its usual message, when Turn on Supports and slice again finds the
// plate too close together for supports.
export const NOT_SLICED_SUPPORTS = (mm) => `Not sliced: with Supports on, instances need ${mm} mm between them.`;
// The Preview step entered while the Layout step's check holds the plate (a settings change that
// the check had not yet answered when the tab was clicked).
export const NOT_SLICED_LAYOUT = 'Not sliced: the layout needs a change first.';

// A sliced plate that expires (wizard/README.md, "A sliced plate that expires"): the wizard's own
// grey message at the moment of expiry, what happened and what to do, with Slice again.
export const EXPIRED_WHAT = 'This plate\'s slice has expired.';
export const EXPIRED_TODO = 'A sliced plate is kept for two hours after it is sliced or after its last print ends. Slice it again to print it; your parts, layout and settings are unchanged.';

// The page's own failures on the Preview step. A plate configuration over its size is the page's
// fault (the page's plates always fit), a failure of the service in the service's words, its
// figures in the detail only.
export function plateConfigurationOverSize(bytes, cap) {
  return {
    code: 'wizard.plate_configuration_over_size',
    ...SERVICE_WORDS,
    retryable: false,
    detail: `plate configuration ${bytes} bytes, cap ${cap}`,
  };
}

export function plateNotReady(detail) {
  return {
    code: 'wizard.plate_not_ready',
    message: 'This plate cannot be sliced: its filament or profile is not one the configuration offers.',
    remedy: 'Choose the filament and the profile on the Settings step, and slice again.',
    retryable: false,
    detail,
  };
}
