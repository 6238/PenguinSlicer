// The location seam: the page's own reload for a new version (wizard/README-details.md,
// "Reloading for a new version"), behind one function that the tests replace.
export function reloadPage(location = globalThis.location) {
  location.reload();
}

// Loads the page again when the browser brings it back whole from its memory (the Back button, in
// Safari and Firefox): the page was left in the middle of leaving, and its tab's locks are gone.
export function reloadWhenBroughtBack(win, reload = reloadPage) {
  win.addEventListener('pageshow', (event) => { if (event.persisted) reload(); });
}

// The sign-in trip (signing-in.js): the page's own address, its path and query, and the
// navigation to /signin.
export function pageAddress(location = globalThis.location) {
  return `${location.pathname}${location.search}`;
}

export function goTo(address, location = globalThis.location) {
  location.assign(address);
}
