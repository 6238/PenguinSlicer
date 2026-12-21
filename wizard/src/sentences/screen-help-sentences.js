// The help icon's and the help overlay's sentences (the documentation's details, "The help icon and
// the help overlay"), part of the page's text table (../sentences.js re-exports every export here,
// with `export *`, which drops a name two files export: every key is prefixed SCREEN_HELP_, never
// HELP alone, which names the view tips'). Each is held to the wording rules by
// tests/sentences-rules.test.js. The help texts themselves are rendered from docs/user/help/ into
// ../help/screen-help-texts.js.

// The help icon's tooltip.
export const SCREEN_HELP_TIP = 'Help';
// The help icon's accessible name, naming the help text it opens (its title, the screen's own name).
export const SCREEN_HELP_NAME = (screen) => `Help: ${screen}`;
// The small word over the help overlay's title.
export const SCREEN_HELP_KIND = 'Help';
// The help overlay's × for a screen reader.
export const SCREEN_HELP_CLOSE = 'Close help';
