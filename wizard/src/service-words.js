// The service's words (contracts/error-report.md, "The service's words"): the one message and
// remedy of every failure of the service, character for character, which every one of the
// wizard's own failures of the service carries (phase 2 review, item 21). They say nothing of how
// the service works inside, name PenguinSlicer developers with no means of reaching them, and
// never offer to try again: a button does that, where `retryable` allows. Kept in a module of its
// own, with no imports, so that the workers' sentences take it without the page's.
export const SERVICE_WORDS = Object.freeze({
  message: 'Something went wrong inside PenguinSlicer.',
  remedy: 'Tell PenguinSlicer developers what you were doing when it happened.',
});
