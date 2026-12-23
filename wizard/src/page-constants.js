// The page's figures, as wizard/README-details.md "Constants" lists them, for the parts of the
// page built so far. The geometry's own figures are in geometry/constants.js. Every time is
// read through the clock seam, so a test moves it.

// The panel's widths (decision 6): each includes itself.
export const PANEL_MIN_PX = 320;
export const WIDTH_TABS_PX = 480;
export const WIDTH_FIGURES_PX = 520;
export const WIDTH_COLUMNS_PX = 680;

// The panel's own tooltip (decision 63).
export const TOOLTIP_DELAY_MS = 150;
export const TOOLTIP_EDGE_PX = 6;

// The panel line's passing use, when the user does not move ("a few seconds"; the mockup's 8).
export const PANEL_LINE_PASSING_S = 8;

// Retrying (the guide, "When the server is slow or cannot be reached"; the one policy of
// docs/specs/2026-12-06-phase-4-after-first-use-design.md, "Retrying: one policy"): the figures of
// the page's retries are here and nowhere else.
export const ROW_SLOW_S = 4;
export const RETRY_QUIET_S = 20;
export const RETRY_TOTAL_S = 300;
// The waits grow: each is the one before it times RETRY_RATIO, from RETRY_FIRST_WAIT_S, up to
// RETRY_MAX_WAIT_S, each spread by up to RETRY_SPREAD either way: 1, 1.4, 2, 2.8 … 45, then 60.
export const RETRY_FIRST_WAIT_S = 1;
export const RETRY_RATIO = 1.414;
export const RETRY_MAX_WAIT_S = 60;
export const RETRY_SPREAD = 0.1;
// No sequence is fast for long: one failing request makes at most RETRY_WINDOW_ATTEMPTS attempts
// in any RETRY_WINDOW_S, whatever else happens on the page.
export const RETRY_WINDOW_ATTEMPTS = 12;
export const RETRY_WINDOW_S = 60;
// While the wait before the next attempt is longer than this, the amber line offers Try now and Stop.
export const RETRY_LONG_WAIT_S = 15;
// A request that spends a call to Onshape is tried at most this many times for the codes of
// Onshape or the sign-in not answering, then fails.
export const ONSHAPE_TRIES = 3;
// Inside Onshape's panel: the most picks sent to the front server at once; a further click
// waits for one of them to end. The front server shares one call of the same answer between
// picks made at once, so that none is spent twice.
export const PICKS_AT_ONCE = 3;

// The loop guard (loop-guard.js): the most calls of one kind each primitive makes in any
// LOOP_GUARD_WINDOW_S before that kind is stopped. Honest peak: about 60 requests of one path a
// minute (the printer's status every second for 30 s after a pairing; a slice asked every 2 s;
// the page's lines posted every 2 s), a message to Onshape's page at most once a click. The fault
// of Sun 2026-12-06 sent 60 messages a second (3,600 a minute) and three lines with each. A joined
// run, whose intervals are near zero, raises them by the page's tag
// `penguinslicer-loop-guard-times` (the front server's PENGUIN_LOOP_GUARD_TIMES), never here.
export const LOOP_GUARD_WINDOW_S = 60;
export const LOOP_GUARD_CEILINGS = { request: 300, message: 60, line: 300 };
export const ATTEMPT_TIMEOUT_S = 15;
export const UPLOAD_ATTEMPT_TIMEOUT_S = 60;

// Progress streams (the guide, "When the server is slow or cannot be reached"): a stream failing
// to reopen this long, or open and carrying nothing this long, counts as a failed request; asking
// in place of a stream, every POLL_S (proposed: "every second or two").
export const STREAM_REOPEN_FAIL_S = 20;
export const STREAM_SILENT_S = 45;
export const POLL_S = 2;

// Submitting a plate (wizard/README-details.md, "Submitting a plate"): one submission's body at
// most; the times a submission's missing parts are uploaded again before a third slice.part_missing
// is shown as a failure (proposed); the two hours a sliced file is kept, by which the page tells
// a slice service that restarted from a sliced file that expired; the Reconnected line's time on
// the slicing card (proposed: the mockup's 5 s).
export const MAX_PLATE_CONFIGURATION_BYTES = 1_048_576;
export const PART_MISSING_TRIES = 2;
export const SLICED_FILE_KEEP_S = 7_200;
export const RECONNECTED_LINE_S = 5;

// The printer (phase 5; wizard/README-details.md, "The printer, from phase 5"): the printer's
// status asked every PRINTER_POLL_S, within the user's 120 status requests a minute; the printer
// details open after DETAILS_OPEN_MS of the pointer's rest on the icon and close DETAILS_CLOSE_MS
// after it leaves the icon and the details (decision 44). The news window (the design of Mon
// 2026-12-07, "News"): an ending of the printer's last print is news for NEWS_WINDOW_H from its
// end, one figure for the badge, the ending at the head of the plate-clear line, the sender's card
// of the last print and the last-print note (decision 60's 12 hours). Each module that reads it
// takes it as a setting (`newsWindowMs`), which a test sets. An ending's time is exact when the
// last moment the print was heard going and the moment its end was read are at most
// EXACT_WITHIN_S apart (the contract's figure, "When it ended").
export const PRINTER_POLL_S = 10;
// After a pairing in this tab, the status is asked every PAIRED_POLL_S until its state is no longer
// not_heard_from, for PAIRED_POLL_FOR_S at most (the contract's "Asking every second after a
// pairing"): 30 more requests in that minute, within the user's 120.
export const PAIRED_POLL_S = 1;
export const PAIRED_POLL_FOR_S = 30;
export const DETAILS_OPEN_MS = 150;
export const DETAILS_CLOSE_MS = 300;
export const NEWS_WINDOW_H = 12;
export const NEWS_WINDOW_MS = NEWS_WINDOW_H * 3_600_000;
export const EXACT_WITHIN_S = 40;
// A rate limit of printer delivery's whose Retry-After is missing or cannot be read (the contract
// always sends one, 1 to 60 seconds): the pairing form and Send stay off for its longest, a minute.
export const PAIRING_RATE_LIMIT_FALLBACK_S = 60;
// A change of the access code or the IP address (the contract's "What the tab does"): the tab keeps
// the value it sent until the change's first result or CONNECTION_CHANGE_KEEP_S after Save, as long
// as the relay holds it, and sends it again within that time only.
export const CONNECTION_CHANGE_KEEP_S = 600;

// A camera picture (wizard/README-details.md, "The camera view"): how long the browser's decoder is
// given for its one picture, which takes it a small fraction of a second.
export const PICTURE_DECODE_S = 10;

// Reloading for a new version (the guide, "The page reloading itself for a new version"): the
// time since the user last interacted before the page reloads itself.
export const RELOAD_IDLE_S = 120;

// The browser's storage (the guide, "What the browser keeps"): PLATE_UNUSED_H is in storage.js.

// A part's picture on its row (decision 18): the mockup's 44 px, and the colours for the parts of
// a plate, in turn: the mockup's, but for three that were close to the Layout view's selection
// blue (its slate blue, lavender and sky blue), changed on the owner's order (item 29) to sage,
// mauve and peach. Each is at least 30 (CIEDE2000) from the selection blue.
export const PICTURE_CSS_PX = 44;
export const PART_COLOURS = [0xb4bf96, 0xd6a6c8, 0x9cc9b0, 0xd6c08f, 0xc9a0a0, 0xe0b090, 0xb0b0b0];

// The main thread is never held longer than this (the guide, "Keeping the page answering").
export const MAIN_THREAD_HOLD_MS = 250;
