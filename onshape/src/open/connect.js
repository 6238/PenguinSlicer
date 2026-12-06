// The Connect page's one script (contracts/onshape-front-server.md, "The Connect page"), served
// without a sign-in at /open/connect.js: it holds none of the wizard's code and no secret.
import { startConnectPage } from './connect-page.js';

startConnectPage({ doc: document, win: window });
