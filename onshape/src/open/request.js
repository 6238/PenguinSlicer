// The small scripts' own requests (contracts/onshape-front-server.md, "The headers of a page in
// Onshape's panel"): the Connect page holds none of the wizard's code, so it asks who is signed in
// and sends its lines itself, with the first two headers of a page in Onshape's panel, the page's
// version and, on its POST, the wizard's mark. Each request is made once: the lines are never
// retried, and a question that gets no answer is told as such.

const ATTEMPT_MS = 15_000;

// createOpenApi({fetch, version, pageId}):
//   post(path, {json, keepalive}) resolves to {ok, status} or {ok: false, dropped: true}
//   whoIsSignedIn() resolves to {outcome: 'signed_in', me}, {outcome: 'not_signed_in', report}
//     (a 401 with its error report) or {outcome: 'no_answer'} (anything else)
export function createOpenApi({ fetch, version, pageId }) {
  const headers = () => ({ 'X-PenguinSlicer-Page': version ?? '', 'X-PenguinSlicer-In': 'onshape', 'X-PenguinSlicer-Page-Id': pageId });
  const bounded = () => (typeof AbortSignal !== 'undefined' && AbortSignal.timeout ? AbortSignal.timeout(ATTEMPT_MS) : undefined);
  return {
    async post(path, { json, keepalive = false } = {}) {
      try {
        const answer = await fetch(path, {
          method: 'POST', credentials: 'same-origin', cache: 'no-store', keepalive, signal: bounded(),
          headers: { ...headers(), 'X-PenguinSlicer-Wizard': '1', 'Content-Type': 'application/json' },
          body: JSON.stringify(json),
        });
        return answer.ok ? { ok: true, status: answer.status } : { ok: false, dropped: true, status: answer.status };
      } catch {
        return { ok: false, dropped: true };
      }
    },
    async whoIsSignedIn() {
      try {
        const answer = await fetch('/api/me', { method: 'GET', credentials: 'same-origin', cache: 'no-store', headers: headers(), signal: bounded() });
        const body = await answer.json().catch(() => null);
        if (answer.status === 200 && body && body.user) return { outcome: 'signed_in', me: body };
        if (answer.status === 401 && body && typeof body.message === 'string') return { outcome: 'not_signed_in', report: body };
        return { outcome: 'no_answer' };
      } catch {
        return { outcome: 'no_answer' };
      }
    },
  };
}
