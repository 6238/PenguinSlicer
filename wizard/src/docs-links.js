// Every link of the page's to a documentation page, in one place (the user documentation's design,
// "The old guide pages move"; its details' "The wizard's links"). Each is a relative address, so it
// reaches the same front server from a tab, from Onshape's panel and on one machine. Each address is
// written whole as a string literal, /docs/<page> or /docs/<page>#<anchor>: docs/user/render.py reads
// those literals into docs/user/published.json, and the documentation check fails when one stops
// resolving. A page id or anchor linked here is never just renamed (docs/user/README.md).
export const DOCS_LINKS = Object.freeze({
  // the printer connector: checking and starting it, restarting it, after the update, starting it on
  // the computer it runs on, moving it to another computer, and bringing it up to date
  connectorCheckAndStart: '/docs/run-the-printer-connector#check-that-it-is-running',
  connectorRestart: '/docs/run-the-printer-connector#restart-it',
  connectorAfterUpdate: '/docs/run-the-printer-connector#after-the-update-getting-your-printer-back',
  connectorStart: '/docs/run-the-printer-connector#start-it',
  connectorMoving: '/docs/run-the-printer-connector#moving-the-printer-connector-to-another-computer',
  connectorUpdate: '/docs/run-the-printer-connector#bringing-the-printer-connector-up-to-date',
  // how to pair a printer: the how-to page that sets one up
  pairPrinter: '/docs/set-up-a-printer',
  // what the two modes change on the printer, and where to find them on its screen
  modesChange: '/docs/printer-models#what-this-changes-on-the-printer',
  modesWhere: '/docs/printer-models#turning-the-two-modes-on',
  // the models list, for a model no family holds
  models: '/docs/printer-models#which-models-penguinslicer-sends-to',
  // connecting Claude, from the Claude screen
  claude: '/docs/claude#connect-claude',
});

// Each family's section of the page on printer models, by the model names it holds.
export const FAMILY_LINKS = Object.freeze([
  [/^Bambu Lab H2/, '/docs/printer-models#the-h2-family-the-bambu-lab-h2s'],
  [/^Bambu Lab X1/, '/docs/printer-models#the-x1-family-the-bambu-lab-x1-carbon-x1-and-x1e'],
  [/^Bambu Lab P1/, '/docs/printer-models#the-p1-family-the-bambu-lab-p1p-and-p1s'],
  [/^Bambu Lab A1/, '/docs/printer-models#the-a1-family-the-bambu-lab-a1-and-a1-mini'],
  [/^Bambu Lab P2S/, '/docs/printer-models#the-bambu-lab-p2s'],
]);
