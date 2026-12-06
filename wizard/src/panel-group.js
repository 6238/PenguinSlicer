// The current group inside Onshape's panel (wizard/README-details.md, "The current group";
// contracts/wizard-front-server.md, "The group follows the document, where the user belongs to
// it"). The page chooses it when it opens, from the GET /api/me it already makes, before it takes
// up a stored plate:
//   1. that request names the panel context's company (X-PenguinSlicer-Onshape-Company), unless
//      the panel context has none or the browser remembers, from the last NOT_IN_COMPANY_H, that
//      this user is not in it; the front server then reads the user's groups again from Onshape;
//   2. the company among the answer's groups is the current group;
//   3. otherwise the group a tab would open in (home.js, chooseByUser), and the browser remembers
//      for NOT_IN_COMPANY_H that this user is not in that company, so that a shared or public
//      document costs its one call to Onshape once a day at most.
// That the panel context's company is the document's company, and one of the user's groups' ids,
// is BELIEVED (the design's "What is believed"); the line group_chosen says which step chose.
import { chooseByUser } from './home.js';

export const NOT_IN_COMPANY = 'penguinslicer.onshape_not_in_company';
export const NOT_IN_COMPANY_H = 24;

const same = (a, b) => typeof a === 'string' && typeof b === 'string' && a.toLowerCase() === b.toLowerCase();

// createPanelGroup({keep, clock, company, expectedUser, record}):
//   keep           the browser's small findings (seams/browser-storage.js, browserKeep)
//   company        the panel context's company id, or null
//   expectedUser() the user the page expects to be signed in before it asks: the loop guard's
//                  signed-in user when it holds a finding, else the panel context's user, or null
//   record(kind, fields)  a line of the page's
// companyHeader(): the company to name on GET /api/me, or null.
// choose({own, stored, groups, user}): the current group (the home's chooseGroup, called by the
//   storage module with /api/me's list and user), always one of `groups`; the first call of a load
//   writes the line group_chosen and, when the user is not in the company it named, the memory.
export function createPanelGroup({ keep, clock, company, expectedUser = () => null, record }) {
  let named = false;
  let told = false;

  const memory = () => {
    const kept = keep.get(NOT_IN_COMPANY);
    return kept && typeof kept === 'object' && !Array.isArray(kept) ? kept : {};
  };
  const remembered = () => {
    if (!company) return false;
    const found = memory()[company.toLowerCase()];
    if (!found || !Number.isFinite(found.at_ms) || clock.now() - found.at_ms >= NOT_IN_COMPANY_H * 3600 * 1000) return false;
    const expected = expectedUser();
    return !expected || same(found.user, expected);
  };

  return {
    companyHeader() {
      if (!company || remembered()) return null;
      named = true;
      return company;
    },
    choose({ own = null, stored = null, groups, user = null }) {
      const inIt = company ? groups.find((g) => same(g.id, company)) : null;
      let how;
      if (inIt) how = 'company';
      else if (!company) how = 'no_company';
      else if (named) how = 'not_in_company';
      else how = 'remembered';
      if (!told) {
        told = true;
        record('group_chosen', { how });
        if (how === 'not_in_company' && user) {
          keep.set(NOT_IN_COMPANY, { ...memory(), [company.toLowerCase()]: { user, at_ms: clock.now() } });
        }
      }
      return inIt ? inIt.id : chooseByUser({ own, stored, groups });
    },
  };
}
