// The small window's last page's one script (contracts/onshape-front-server.md, "The small
// window's last page"), served without a sign-in at /open/window-end.js.
import { endWindow } from './window-end-page.js';

endWindow({ doc: document, win: window });
