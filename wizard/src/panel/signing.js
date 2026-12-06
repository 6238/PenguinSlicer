// What the panel shows of signing in and out (wizard/README-details.md, "Signing in and signing
// out", "Sign-out"; never drawn by the mockup, so in its patterns):
//   - a trip to sign in that failed: a red message in place of the step's content, with the front
//     server's two sentences, that the user's work is kept in this browser, and Sign in with
//     Onshape, which makes the trip again;
//   - the quiet Sign out link under Back and Next, on every step, where the page's home has one.
import { SIGN_IN_WITH_ONSHAPE } from '../../../onshape/src/onshape-sentences.js';
import { SIGN_OUT, WORK_KEPT } from '../sentences.js';
import { message } from './telling.js';

// The failed trip's message: the report's `message` and `remedy`, WORK_KEPT, and the button.
export function signInFailedMessage(report, again) {
  return message({
    kind: 'error', what: report.message, todo: report.remedy, more: [WORK_KEPT],
    actions: [{ label: SIGN_IN_WITH_ONSHAPE, primary: true, onClick: again }],
  });
}

// createSignOutLink(root, {signOut, present}): shows the link when `present` (the page's home has
// one) and sends the sign-out on a click, once; the link is busy while it is under way.
export function createSignOutLink(root, { signOut, present }) {
  const foot = root.querySelector('#nav-foot');
  const link = root.querySelector('#sign-out');
  link.textContent = SIGN_OUT;
  foot.hidden = !present;
  link.addEventListener('click', async () => {
    if (link.getAttribute('aria-busy') === 'true') return;
    link.setAttribute('aria-busy', 'true');
    const left = await signOut();
    if (!left) link.removeAttribute('aria-busy');
  });
  return { link };
}
