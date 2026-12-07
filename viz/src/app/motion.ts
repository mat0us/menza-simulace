/* Plynulý přechod kamery mezi pohledy. */
import {UI, type App} from './state';
import {draw} from './draw';

export function animateCamera(a: App, from: any) {
  if (a.cameraFrame) cancelAnimationFrame(a.cameraFrame);
  if (a.reduced || !a.canvas.animate) { a.cameraMotion = null; draw(a); return; }
  const started = performance.now(); a.cameraMotion = {from, progress: 0};
  const step = (now: number) => {
    const k = Math.min(1, (now - started) / UI.motion);
    a.cameraMotion = {from, progress: 1 - (1 - k) ** 3}; draw(a);
    if (k < 1) a.cameraFrame = requestAnimationFrame(step); else { a.cameraFrame = 0; a.cameraMotion = null; draw(a); }
  };
  a.cameraFrame = requestAnimationFrame(step);
}

export function cancelCameraMotion(a: App) {
  if (a.cameraFrame) cancelAnimationFrame(a.cameraFrame);
  a.cameraMotion = null;
}
