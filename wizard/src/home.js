// The page's home: where the wizard runs, and the three things about signing in and the group
// that depend on it (wizard/README-details.md, "Signing in and signing out", "The current group").
// Each is one replaceable piece, so that phase 4's home, Onshape's right panel, slots in beside
// this one without rework elsewhere:
//   trip(returnPath)   how the trip to Onshape is made. In a tab, the whole tab goes to /signin
//                      and comes back to `returnPath`. In the panel (phase 4) a Connect button
//                      opens a small window that makes it.
//   signOut            whether the page has a Sign out link. In a tab it has; in the panel none.
//   offersGroups       whether a user in several groups may choose the current group (the group
//                      details). In a tab, yes; in the panel the group follows the document.
//   chooseGroup(seen)  the current group when the page opens, from what the browser has seen:
//                      {own, stored, groups}, `own` the group of the tab's own stored plate, `stored`
//                      the user's stored choice (each a group id, or null), `groups` /api/me's list.
//                      Always one of `groups`.

// The address that starts the trip, coming back to `returnPath` (the contract's `GET /signin`).
export function signInAddress(returnPath) {
  return `/signin?return=${encodeURIComponent(returnPath)}`;
}

// The trip made by the whole tab: `go(address)` is the navigation (the location seam).
export function fullPageTrip(go) {
  return (returnPath) => go(signInAddress(returnPath));
}

// The current group chosen by the user: the tab's own plate's group while the user still has it
// (a refreshed tab goes on in its group), otherwise the stored choice when the user still has it,
// otherwise the first of the user's groups.
export function chooseByUser({ own = null, stored = null, groups }) {
  const has = (id) => typeof id === 'string' && groups.some((g) => g.id === id);
  if (has(own)) return own;
  if (has(stored)) return stored;
  return groups[0].id;
}

// The page in a browser tab, outside Onshape (phases 2 and 3).
export function tabHome({ go }) {
  return { name: 'tab', trip: fullPageTrip(go), signOut: true, offersGroups: true, chooseGroup: chooseByUser };
}
