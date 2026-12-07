/* Barvy scény z CSS tokenů hostitele. Světlý i tmavý motiv; kontrast se dopočítá, aby text a série zůstaly čitelné. */
import {api as M} from '../scene/space';
import type {App} from './state';

export function tuneTheme(a: App) {
  const {root} = a;
  if (!root.style?.setProperty) return;
  const probe = document.createElement('span'), sample = document.createElement('canvas').getContext('2d')!;
  root.append(probe);
  let backdrop = window.matchMedia('(prefers-color-scheme: dark)').matches ? [24, 24, 24] : [255, 255, 255];
  const read = (expression: string) => {
    probe.style.color = expression; sample.clearRect(0, 0, 1, 1); sample.fillStyle = getComputedStyle(probe).color; sample.fillRect(0, 0, 1, 1);
    const rgba = Array.from(sample.getImageData(0, 0, 1, 1).data), alpha = rgba[3] / 255;
    return rgba.slice(0, 3).map((v, i) => Math.round(v * alpha + backdrop[i] * (1 - alpha)));
  };
  const mix = (x: number[], y: number[], k: number) => x.map((v, i) => Math.round(v + (y[i] - v) * k));
  const lum = (x: number[]) => x.map(v => v / 255).map(v => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4).reduce((n, v, i) => n + v * [.2126, .7152, .0722][i], 0);
  const contrast = (x: number[], y: number[]) => (Math.max(lum(x), lum(y)) + .05) / (Math.min(lum(x), lum(y)) + .05);
  const bg = read('var(--mx-bg)'); backdrop = bg;
  const ink = read('var(--foreground,light-dark(#202522,#f3f5f3))');
  const neutral = contrast([0, 0, 0], bg) > contrast([255, 255, 255], bg) ? [0, 0, 0] : [255, 255, 255];
  const safe = (color: number[], backgrounds: number[][], minimum: number) => {
    for (let i = 0; i <= 100; i++) { const c = mix(color, neutral, i / 100); if (backgrounds.every(b => contrast(c, b) >= minimum)) return c; }
    return neutral;
  };
  const fg = safe(ink, [bg], 7), surface = mix(bg, fg, .03), floor = mix(surface, fg, .10);
  const set = (key: string, value: number[]) => root.style.setProperty(key, `rgb(${value.join(',')})`);
  set('--mx-ink', fg); set('--mx-muted', safe(read('var(--muted-foreground,light-dark(#54615a,#b6c0b9))'), [bg, surface], 4.6));
  ['#1766a0', '#a65309', '#27704b', '#a3447f'].forEach((fallback, i) => set('--mx-series-' + (i + 1), safe(safe(read(`var(--viz-series-${i + 1},${fallback})`), [bg, surface, floor], 4.6), [mix(surface, fg, .22)], 3.1)));
  probe.remove();
}

export function readPalette(a: App) {
  const {root} = a;
  tuneTheme(a);
  const probe = document.createElement('span'); root.append(probe);
  const sample = document.createElement('canvas').getContext('2d')!;
  const color = (token: string) => { probe.style.color = `var(${token})`; const value = getComputedStyle(probe).color; sample.clearRect(0, 0, 1, 1); sample.fillStyle = value; sample.fillRect(0, 0, 1, 1); return Array.from(sample.getImageData(0, 0, 1, 1).data).slice(0, 3); };
  a.palette = {bg: color('--mx-scene'), fg: color('--mx-ink'), green: color('--mx-fixture'), timber: color('--mx-timber'), grass: color('--mx-grass'), glass: color('--mx-glass'), line: color('--mx-series-1'), cash: color('--mx-series-2'), lost: color('--mx-series-3'), done: color('--mx-series-4'), font: parseFloat(getComputedStyle(root).fontSize), fontFamily: getComputedStyle(root).fontFamily};
  probe.remove(); a.cache.meshes = M.sceneGeometry(a.data, a.scenario, a.palette);
}
