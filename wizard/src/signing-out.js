// Sign out (wizard/README-details.md, "Sign-out"; the contract's `POST /api/signout`): outside
// Onshape, from phase 3, the quiet link at the foot of every step. The page asks the front server
// to end the sign-in (with the wizard's mark, as every changing request carries), waits until
// every write of the browser's storage asked so far is done, and goes to the front server's
// signed-out page. The stored work is left where it is: it is shown again only to the same user,
// dropped after PLATE_UNUSED_H without use, and cleared when a different user signs in.
export const SIGNED_OUT_PAGE = '/signed-out';

// createSignOut({api, storage, go, notify, signIn}) → signOut(): resolves true once the page
// leaves for the signed-out page; false when the front server refused (its report shown as a
// notification), or when a sign-out is already under way. `signIn` (signing-in.js) is told
// before the request that the page is leaving, so that another request answered
// front.not_signed_in meanwhile makes no trip; told again to stay when the sign-out is refused.
export function createSignOut({ api, storage, go, notify, signIn = null }) {
  let going = false;
  return async function signOut() {
    if (going) return false;
    going = true;
    const stay = signIn ? signIn.signingOut() : () => {};
    const answer = await api.post('/api/signout');
    if (!answer.ok) {
      going = false;
      stay();
      if (answer.report) notify({ kind: 'error', what: answer.report.message, todo: answer.report.remedy, key: 'sign-out' });
      return false;
    }
    await storage.written();
    go(SIGNED_OUT_PAGE);
    return true;
  };
}
