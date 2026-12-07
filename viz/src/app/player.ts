/* Přehrávání: spuštění, pauza a plynutí času. */
import {draw} from './draw';
import {save} from './persistence';
import type {App} from './state';

export function stop(a: App) {
  a.playing = false; cancelAnimationFrame(a.frame);
  a.$('play').textContent = 'Přehrát'; a.$('play').setAttribute('aria-pressed', 'false');
}

function tick(a: App, now: number) {
  if (!a.playing) return;
  const dt = Math.min(80, now - a.last); a.last = now;
  a.time = Math.min(a.scenario.end, a.time + dt / 1000 * Number(a.$('speed').value)); draw(a, dt);
  if (a.time >= a.scenario.end) { stop(a); save(a); return; }
  a.frame = requestAnimationFrame(now2 => tick(a, now2));
}

/** Tlačítko Přehrát / Pozastavit. */
export function togglePlay(a: App) {
  const {$} = a;
  if (a.playing) { stop(a); $('announcement').textContent = a.canvas.getAttribute('aria-label'); }
  else {
    if (a.time >= a.scenario.end) { a.time = a.scenario.start; a.cache.people = new Map(); }
    a.playing = true; a.last = performance.now(); $('play').textContent = 'Pozastavit'; $('play').setAttribute('aria-pressed', 'true');
    a.frame = requestAnimationFrame(now => tick(a, now));
  }
  save(a);
}
