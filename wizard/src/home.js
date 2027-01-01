// The page's home: where the wizard runs, and the two things about signing in that depend on it
// (wizard/README-details.md, "Signing in and signing out"). Each is one replaceable piece, so that
// Onshape's right panel (panel-home.js) stands beside this one without rework elsewhere:
//   trip(returnPath)   how the trip to Onshape is made. In a tab, the whole tab goes to /signin
//                      and comes back to `returnPath`. In the panel a Connect button opens a small
//                      window that makes it.
//   signOut            whether the page has a Sign out link. In a tab it has; in the panel none.

// The address that starts the trip, coming back to `returnPath` (the contract's `GET /signin`).
export function signInAddress(returnPath) {
  return `/signin?return=${encodeURIComponent(returnPath)}`;
}

// The trip made by the whole tab: `go(address)` is the navigation (the location seam).
export function fullPageTrip(go) {
  return (returnPath) => go(signInAddress(returnPath));
}

// The page in a browser tab, outside Onshape.
export function tabHome({ go }) {
  return { name: 'tab', trip: fullPageTrip(go), signOut: true };
}
