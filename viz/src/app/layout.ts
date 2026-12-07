import {draw} from './draw';
import {save} from './persistence';
import {applyLayout, readMode, syncShell} from './shell';
import type {App} from './state';

export function setPanel(a: App, open: boolean) {
  a.shell.panel = open; syncShell(a);
  if (!applyLayout(a, true)) draw(a);
  save(a);
}

export function resize(a: App) {
  const {canvas, ctx, shell} = a;
  const box = a.stageEl.getBoundingClientRect(), mode = readMode(a);
  a.width = Math.max(240, box.width || 736); a.height = Math.max(160, box.height || 490);
  if (mode !== shell.mode) { shell.mode = mode; syncShell(a); }
  const dpr = Math.min(2, window.devicePixelRatio || 1);
  canvas.width = Math.round(a.width * dpr); canvas.height = Math.round(a.height * dpr); ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  applyLayout(a, false); draw(a);
}
