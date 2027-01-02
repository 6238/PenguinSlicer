// "with Claude" after the name of a user who sent, stopped, answered or saved something through Claude
// (contracts/wizard-front-server.md, "What was asked through Claude"). `person` is the answer's own
// object ({name, you?, via?}) and `who` how the sentence names them, "Alex Chen" or "you".
//   throughClaude(person)   whether its `via` says so
//   named(who, person)      "Alex Chen with Claude": where the name ends a line or a clause
//   acting(who, person)     "Alex Chen, with Claude,": where a verb follows the name
import { CLAUDE_ACTING, CLAUDE_NAMED } from './sentences/claude-sentences.js';

export const throughClaude = (person) => person !== null && typeof person === 'object' && person.via === 'claude';
export const named = (who, person) => (throughClaude(person) ? CLAUDE_NAMED(who) : who);
export const acting = (who, person) => (throughClaude(person) ? CLAUDE_ACTING(who) : who);
