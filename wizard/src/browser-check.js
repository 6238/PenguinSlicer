// Whether this browser can run the wizard at all, asked before the wizard's modules run
// (wizard/README-details.md, "Browsers"). A browser that cannot (Internet Explorer; a Safari older than
// 16.4) would show a panel that does nothing: it is given one sentence in its place. It asks what the
// browser can do, never its name. This file alone is a plain script in the JavaScript of 2009, since
// a browser that cannot run the wizard must be able to run it.
(function () {
  function can() {
    try {
      if (!('noModule' in document.createElement('script'))) return false;       // modules
      if (!window.WebGL2RenderingContext) return false;                          // the 3D views
      new RegExp('(?<!a)b');                                                     // settings.js
      new window.DecompressionStream('deflate-raw');                             // the layer preview
      return window.CSS.supports('container-type', 'inline-size');               // the panel's layout
    } catch (error) {
      return false;
    }
  }
  if (can()) return;
  var sentence = document.createElement('p');
  sentence.id = 'browser-too-old';
  sentence.style.margin = '24px';
  sentence.style.font = '14px/20px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif';
  sentence.appendChild(document.createTextNode('PenguinSlicer does not work in this browser. Use a current version of Chrome, Edge, Firefox, Safari or Brave.'));
  var panel = document.getElementById('wizard');
  panel.parentNode.insertBefore(sentence, panel);
  panel.style.display = 'none';
}());
