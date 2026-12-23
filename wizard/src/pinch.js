// Safari on a Mac tells a page of a trackpad pinch by its own gesture events, and zooms the whole page
// when the page does nothing; every other browser tells of it as a wheel with Ctrl held, which the 3D
// views already take as a zoom. pinchAsWheel(canvas) makes the first into the second. A browser
// without gesture events never calls it, and one with a touch screen tells the views of the fingers
// themselves, so nothing is done there.
const DELTA_PER_LOG_SCALE = 100;       // Chromium's own figure for a pinch

export function pinchAsWheel(canvas, win = globalThis) {
  if ('ontouchstart' in win) return;
  let scale = 1;
  canvas.addEventListener('gesturestart', (event) => { event.preventDefault(); scale = event.scale || 1; });
  canvas.addEventListener('gesturechange', (event) => {
    event.preventDefault();
    if (!(event.scale > 0)) return;
    const deltaY = -DELTA_PER_LOG_SCALE * Math.log(event.scale / scale);
    scale = event.scale;
    canvas.dispatchEvent(new win.WheelEvent('wheel', {
      deltaY, ctrlKey: true, clientX: event.clientX, clientY: event.clientY, bubbles: true, cancelable: true,
    }));
  });
  canvas.addEventListener('gestureend', (event) => event.preventDefault());
}
