// The fixture's own sentences of the wizard.
export * from './sentences/printers-sentences.js';

export const SERVER_SLOW = (seconds) => (seconds > 0
  ? `The server is being slow. Your browser is retrying in ${seconds} s.`
  : 'The server is being slow. Your browser is retrying now.');
