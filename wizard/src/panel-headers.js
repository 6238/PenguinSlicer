// The headers of a page in Onshape's panel (contracts/onshape-front-server.md, "The headers of a
// page in Onshape's panel"), added by the module that makes every request (api.js, extraHeaders)
// beside the headers of every request:
//   X-PenguinSlicer-In: onshape and X-PenguinSlicer-Page-Id, always;
//   X-PenguinSlicer-Onshape-Document, when the panel context has a document;
//   X-PenguinSlicer-Onshape-User, when it has a user and the loop guard has not stopped it, and
//     not on the question of who is signed in after a trip by Connect (withoutOnshapeUser);
//   X-PenguinSlicer-Onshape-Company, only on GET /api/me, while the browser does not remember that
//     the user is not in that company (panel-group.js).
// The current group, X-PenguinSlicer-Group, is the api's own, as in a tab.

// panelHeaders({context, pageId, guard, group}) gives extraHeaders(method, path, options).
export function panelHeaders({ context, pageId, guard, group }) {
  return (method, path, options = {}) => {
    const headers = { 'X-PenguinSlicer-In': 'onshape', 'X-PenguinSlicer-Page-Id': pageId };
    if (context.headers.document) headers['X-PenguinSlicer-Onshape-Document'] = context.headers.document;
    if (!options.withoutOnshapeUser) {
      const user = guard.headerUser();
      if (user) headers['X-PenguinSlicer-Onshape-User'] = user;
    }
    if (path.split('?')[0] === '/api/me') {
      const company = group.companyHeader();
      if (company) headers['X-PenguinSlicer-Onshape-Company'] = company;
    }
    return headers;
  };
}
