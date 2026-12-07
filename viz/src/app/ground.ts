/* Načtení ortofota (podlaha terénu). Chybí-li v datech nebo prostředí nemá `Image` (testy), scéna jede bez něj. */
import type {GroundTexture} from '../types';
import {syncView} from './presentation';
import type {App} from './state';

export function loadGround(a: App, redraw: () => void) {
  const ground = a.data.architecture?.ground as GroundTexture | undefined;
  if (!ground) return;
  const around = a.data.architecture?.surroundings;
  const credit = `${ground.attribution}${around ? ` · ${around.attribution}` : ''} · ${ground.licenceName}`;
  a.$('credit').textContent = credit;
  a.$('ground-note').textContent = `${credit}, staženo ${ground.retrieved}. ${ground.note}` +
    (around ? ` Budovy a stromy okolí: ${around.note} ${around.licence}` : '');
  if (typeof Image === 'undefined') return;
  const image = new Image();
  image.onload = () => { a.ground = image; a.cache.ground = image; syncView(a); redraw(); };
  image.src = ground.image;
}
