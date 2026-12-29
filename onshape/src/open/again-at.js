// The failed sign-in page's one script when Onshape asked PenguinSlicer to wait
// (contracts/wizard-front-server.md, "Signing in"), served without a sign-in at /open/again-at.js.
import { showAgainAt } from './again-at-page.js';

showAgainAt({ doc: document });
