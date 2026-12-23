# PenguinSlicer in browsers other than Chrome

What Safari, Firefox, Brave and Internet Explorer document about the things PenguinSlicer's page
uses, read on Wed 2026-12-23, and what the page does about each. No browser but Chromium was run.
A line marked **believed** has no document behind it, or follows from documents without being
stated by one.

## Findings

"Broken" means that PenguinSlicer would have failed there without the fix in the last column.

| Feature | Browser | What the documentation says | Broken | What the page does |
|---|---|---|---|---|
| The cookie in Onshape's panel | Safari | Cookies from other sites are blocked. The Storage Access API gives them after a click, once the user has pressed or typed something on the site itself in the last 30 days of use; passing through it does not count ([WebKit](https://webkit.org/blog/11545/updates-to-the-storage-access-api/)) | Yes | A Continue button in the small window, then a second press of Connect that asks the browser |
| The same | Firefox | A page inside another site gets cookies and storage kept apart from those of its own tab; the same API gives the shared cookies ([MDN](https://developer.mozilla.org/en-US/docs/Web/Privacy/Guides/State_Partitioning)). Firefox asks the user only past a number of sites ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/Storage_Access_API)) | Yes | The same |
| The same | Brave | Cookies from other sites are blocked and "Brave disables the storage access API" ([Brave](https://brave.com/privacy-updates/24-google-sign-in-permission/)); its own test expects every request to be refused with no question ([Brave's source](https://github.com/brave/brave-core/blob/master/browser/storage_access_api/api_browsertest.cc)) | Yes | The panel says so and links to PenguinSlicer in its own tab. [An open choice](#open-choice-signing-in-inside-onshape-in-brave) |
| Keeping access when the panel loads again | All | A frame that loads itself again keeps its access ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/Storage_Access_API)); in Safari, loading the whole Onshape page again ends it, and one click gives it back with no question ([WebKit](https://webkit.org/blog/11545/updates-to-the-storage-access-api/)) | Yes | The panel remembers that access was given, and one press asks for it with no window |
| The API inside a frame with `sandbox` | All | The frame needs `allow-storage-access-by-user-activation` ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/Storage_Access_API)). Whether Onshape's frame has `sandbox` is not known | Not known | If refused, the same message and link as in Brave |
| Trackpad pinch on the 3D views | Safari on a Mac | Safari alone sends `gesturestart`, `gesturechange` and `gestureend` ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/GestureEvent)). That it sends no wheel with Ctrl is **believed** | Yes, **believed** | The gesture is turned into that wheel |
| Coming back with the Back button | Safari, Firefox | The page may be restored whole from memory ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/Window/pageshow_event)). That its locks are gone and its trip to sign in half made is **believed** | Yes, **believed** | It loads itself again |
| Web Locks when storage is refused | All | A request may fail with `SecurityError` ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/LockManager/request)) | Yes | The page opens without the lock |
| `user-select` on the step bar | Safari | Needs the `-webkit-` form ([MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/user-select)) | Cosmetic | Both forms |
| Unpacking the layer preview (`DecompressionStream`, `deflate-raw`) | Safari, Firefox | Safari 16.4, Firefox 113 ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/DecompressionStream)) | Only when older | One sentence in place of the page |
| Look-behind in a regular expression | Safari | Safari 16.4 ([MDN](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Regular_expressions/Lookbehind_assertion)); an older one refuses the whole file | Only when older | The same |
| Container queries | All | Chrome 105, Firefox 110, Safari 16 ([MDN](https://developer.mozilla.org/en-US/docs/Web/CSS/@container)) | Only when older | The same |
| WebGL 2 | All | Chrome 56, Firefox 51, Safari 15 ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/WebGL2RenderingContext)) | No | |
| `location.ancestorOrigins` | Firefox | Only from 148 ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/Location/ancestorOrigins)) | No | The page already falls back to the `server` Onshape names |
| Knowing a request came from the wizard (`Origin`, `Sec-Fetch-Site`) | All | `Sec-Fetch-Site` from Firefox 90 and Safari 16.4 ([MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Sec-Fetch-Site)) | No | |
| Progress read as a stream | Safari | No document says it holds back the first bytes; that it does not is **believed** | No | |
| Modules and WebGL 2 | Internet Explorer | Has neither ([modules](https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide/Modules), [WebGL 2](https://developer.mozilla.org/en-US/docs/Web/API/WebGL2RenderingContext)); support for version 11 on the desktop ended on Wed 2022-06-15 ([Microsoft](https://learn.microsoft.com/en-us/lifecycle/announcements/internet-explorer-11-end-of-support)) | Cannot run | One sentence in place of the page |

Onshape itself lists Chrome, Firefox, Safari on a Mac, Opera and Edge, does not list Brave, and does
not support Internet Explorer
([Onshape](https://cad.onshape.com/help/Content/Home/hardware_and_graphics_performance_recommendations.htm)).

## What a person sees

| Browser | In a tab | In Onshape's panel |
|---|---|---|
| Chrome, Edge | PenguinSlicer | Connect once, then PenguinSlicer |
| Safari | PenguinSlicer | The first time: Connect, Continue, Connect again, and Safari's own question. After Onshape's page is loaded again: one press of Connect |
| Firefox | PenguinSlicer | The first time: Connect, Continue, Connect again. After that nothing, or one press |
| Brave | PenguinSlicer | Connect, Continue, Connect again, then the message that the browser does not allow it, with the link to the tab. Allowing cookies from other sites for Onshape is **believed** to make the panel work as in Chrome |
| Internet Explorer | After Onshape's sign-in, if that opens there, one sentence naming browsers that work | Onshape does not support it |

Seen, in Chromium set to block cookies from other sites: the whole of the panel's way, both where the
browser refuses and where it gives access.

## Open choice: signing in inside Onshape in Brave

**What it is.** In Brave, as installed, the panel cannot sign in. The page can only change that by a
change to the sign-in cookie, so it is left as it is and set out here.

**Today.** One cookie serves the tab and the panel. The browser decides whether the panel gets it. The
Connect page asks by the standard call, and Brave refuses that call always.

**Options.**

| | A. Leave it | B. A second cookie for the panel |
|---|---|---|
| What changes | Nothing | A cookie marked `Partitioned`, which a browser keeps for PenguinSlicer inside Onshape alone ([MDN](https://developer.mozilla.org/en-US/docs/Web/Privacy/Guides/Privacy_sandbox/Partitioned_cookies)). The small window cannot set it for the panel, so it must hand the panel a one-time code, which the panel trades for the cookie |
| What a user sees in Brave | The message and the link to the tab, or a panel that works once they allow the cookies | Connect once, as in Chrome |
| What a user sees in Safari and Firefox | Connect twice the first time | Connect once, from Firefox 141 and Safari 26.2 |
| What it costs | Clicks on parts in Onshape are not available in Brave as installed | A new way to be signed in: the code must work once, for seconds, and only for the panel that asked. Signing out in a tab would not sign out the panel. Two cookies to replace when a key changes |

**Not known.** Whether Brave keeps a `Partitioned` cookie, and for how long: it clears what a page
inside another site stored once that site is closed
([Brave](https://brave.com/privacy-updates/7-ephemeral-storage/)), so a user might have to press
Connect at each visit to Onshape. How many people use Brave with Onshape: the log's `panel_page` line
cannot tell Brave from Chrome, but `panel_storage_access` with `refused` counts the panels that
could not sign in.

**Recommendation: A.** The tab does everything but clicks from Onshape, and B adds a second way to be
signed in for a browser Onshape does not list. Look again if the log shows refused panels.
