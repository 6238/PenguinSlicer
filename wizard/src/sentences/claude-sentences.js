// The sentences of the Claude screen (src/config/claude/) and the words "with Claude" beside a name
// (src/with-claude.js), part of the page's text table. Held to the wording rules by
// tests/sentences-rules.test.js.

// ---- "with Claude" beside a name
export const CLAUDE_NAMED = (who) => `${who} with Claude`;
export const CLAUDE_ACTING = (who) => `${who}, with Claude,`;

// ---- the Claude screen
export const CLAUDE_LABEL = 'Claude';
export const CLAUDE_ADD = 'Add to Claude';
export const CLAUDE_ADDRESS = 'Address for Claude';
export const CLAUDE_COPY = 'Copy';
export const CLAUDE_COPIED = 'Copied';
export const CLAUDE_HOW = 'How to connect Claude';
// claude.not_connected and claude.bad_code name this button (front/src/penguin_front/errors.py): change them together
export const CLAUDE_SHOW_CODE = 'Show a connection code';
export const CLAUDE_CODE = 'Connection code';
// what the user gives Claude in a chat
export const CLAUDE_SAY = (code) => `connect to PenguinSlicer, code ${code}`;
export const CLAUDE_CODE_UNTIL = (time) => `Good until ${time}, for one connection.`;
export const CLAUDE_CODE_EARLIER = (time) => `The connection code shown before is good until ${time}. A new one ends it.`;
export const CLAUDE_CODE_OVER = 'The connection code is no longer good.';
export const CLAUDE_CONNECTED = 'Claude is connected.';

// ---- the Claude connections
export const CLAUDE_CONNECTIONS = 'Claude connections';
export const CLAUDE_NONE = 'None yet.';
export const CLAUDE_CLIENT = { claude: 'Claude', claude_code: 'Claude Code' };
export const CLAUDE_MADE = (when) => `Made ${when}`;
export const CLAUDE_LAST_USED = (when) => `Last used about ${when}`;
export const CLAUDE_ENDED = (when) => `PenguinSlicer ended it ${when}, because Claude's sign-in was used a second time. Somebody else may have a copy of it.`;
export const CLAUDE_ENDED_TODO = 'Connect Claude again to go on.';
export const CLAUDE_END = 'End';
export const CLAUDE_END_QUESTION = (client, when) => `End the connection of ${client} made ${when}?`;
export const CLAUDE_END_LINE = 'A print that is going goes on.';
export const CLAUDE_CONNECTION_ENDED = (client) => `Ended the connection of ${client}.`;
