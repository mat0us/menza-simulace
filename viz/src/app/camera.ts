import {animateCamera} from './motion';
import {save} from './persistence';
import {syncView} from './presentation';
import type {App} from './state';
import type {View} from '../types';

/** Přepnutí pohledu: uloží se, a kamera se k němu plynule přesune. */
export function changeView(a: App, next: View) {
  const from = {...a.view, safe: a.shell.safe};
  a.view = next; syncView(a); save(a); animateCamera(a, from);
}
