// The Printers section of the configuration area (several printers' details, "The Printers
// section"), in the interface of ../sections.js. A stub landed by the contracts unit: unit 2W2
// draws its screens (the rows, a printer's screen, a printer connector's screen, Add a printer
// connector, Add a printer). Until then its one screen draws nothing.
export const PRINTERS_LABEL = 'Printers';

export function createPrintersSection(/* {api, store, clock} */) {
  return {
    id: 'printers',
    label: PRINTERS_LABEL,
    first: 'list',
    screens: {
      list: (host) => { host.title(PRINTERS_LABEL, null); },
    },
  };
}
