// The headers of a page in Onshape's panel (contracts/onshape-front-server.md, "The headers of a
// page in Onshape's panel"), added by the module that makes every request (api.js, extraHeaders)
// beside the headers of every request:
//   X-PenguinSlicer-In: onshape and X-PenguinSlicer-Page-Id, always;
//   X-PenguinSlicer-Onshape-Document, when the panel context has a document;
//   X-PenguinSlicer-Onshape-User, when it has a user and the loop guard has not stopped it, and
//     not on the question of who is signed in after a trip by Connect (withoutOnshapeUser).
// The document's company is not sent: where a file is stored has no influence on the printers shown.
// The configuration, X-PenguinSlicer-Group, is the api's own, as in a tab.

// panelHeaders({context, pageId, guard}) gives extraHeaders(method, path, options).
export function panelHeaders({ context, pageId, guard }) {
  return (method, path, options = {}) => {
    const headers = { 'X-PenguinSlicer-In': 'onshape', 'X-PenguinSlicer-Page-Id': pageId };
    if (context.headers.document) headers['X-PenguinSlicer-Onshape-Document'] = context.headers.document;
    if (!options.withoutOnshapeUser) {
      const user = guard.headerUser();
      if (user) headers['X-PenguinSlicer-Onshape-User'] = user;
    }
    return headers;
  };
}
