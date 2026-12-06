// The fake Onshape's page in the window (index.html): the panel's frame, a button for each pick
// it can play (button[data-fake-pick="<name>"]), the messages it refused (#fake-refusals, one
// <li> each) and every message it heard (#fake-heard, one <li> of JSON each). Its behaviour is
// fake-onshape.js's.
import { COMPANY, OTHER_PICKS, PICKS, USER, createFakeOnshape, panelAddress } from './fake-onshape.js';

const query = new URLSearchParams(location.search);
const kind = query.get('kind') === 'assembly' ? 'assembly' : 'partstudio';
const panel = query.get('panel');
const frame = document.getElementById('panel');
const stranger = document.getElementById('stranger');
const onshape = createFakeOnshape();

document.getElementById('fake-kind').textContent = kind === 'assembly' ? 'Assembly' : 'Part Studio';

const add = (list, text) => {
  const item = document.createElement('li');
  item.textContent = text;
  document.getElementById(list).append(item);
};

if (panel) {
  // the panel's address carries the user and the company (SEEN): the examples' unless named
  const address = panelAddress(panel, { kind, origin: location.origin, company: query.get('company') ?? COMPANY, user: query.get('user') ?? USER });
  frame.src = address;
  const panelOrigin = new URL(address).origin;

  window.addEventListener('message', (event) => {
    if (event.source !== frame.contentWindow) return;
    add('fake-heard', JSON.stringify(event.data));
    const { refused, answers = [] } = onshape.receive(event.data);
    if (refused) add('fake-refusals', refused);
    for (const answer of answers) frame.contentWindow.postMessage(answer, panelOrigin);
  });

  for (const name of [...Object.keys(PICKS), ...OTHER_PICKS]) {
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.fakePick = name;
    button.textContent = name;
    button.addEventListener('click', () => {
      const answer = onshape.answer(name);
      if (!answer) { add('fake-refusals', `${name}: no selection request is open`); return; }
      if (name === 'other-origin') stranger.contentWindow.postMessage(answer, '*');
      else frame.contentWindow.postMessage(answer, panelOrigin);
    });
    document.getElementById('fake-picks').append(button, ' ');
  }
}
