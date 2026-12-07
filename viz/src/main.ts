/* Vstup stránky: načte data, sestaví stav, napojí ovládání. Zdrojem pravdy je dataset v `#space-dataset`. */
import * as R from './replay';
import {createApp} from './app/state';
import {draw} from './app/draw';
import {loadGround} from './app/ground';
import {cancelCameraMotion} from './app/motion';
import {wireCamera, wireControls, wireHostState, wirePanel} from './app/events';
import {resize} from './app/layout';
import {restore} from './app/persistence';
import {readMode, syncShell} from './app/shell';
import {select} from './app/select';
import {readPalette} from './app/theme';

(async () => {
  const root = document.getElementById('menza-spatial')!;
  const data = await R.load(JSON.parse(root.querySelector('#space-dataset')!.textContent!));
  const a = createApp(root, data), {$} = a;

  $('day').innerHTML = Object.entries(data.openingHours).map(([key, h]) => `<option value="${key}">${h.label} · ${R.clock(data, {day: key}, 0)}–${R.clock(data, {day: key}, h.close - h.open)}</option>`).join('');
  $('day').value = data.defaultDay;
  $('demand-note').textContent = data.demandNote; $('network-note').textContent = data.networkNote; $('trays').value = String(data.defaultTrays);
  $('population-source').setAttribute('href', data.populationSource); $('hours-source').setAttribute('href', data.hoursSource); $('hours-checked').textContent = ' · ověřeno ' + data.hoursChecked;

  wireControls(a); wireCamera(a); wirePanel(a);
  a.motionMedia.addEventListener?.('change', (e: MediaQueryListEvent) => { a.reduced = e.matches; if (a.reduced) { cancelCameraMotion(a); draw(a); } });

  loadGround(a, () => draw(a));
  const initialState = (window as any).openai?.widgetState;
  if (restore(a, initialState)) a.lastRestoredState = JSON.stringify(initialState);
  a.shell.mode = readMode(a); syncShell(a); select(a, false); resize(a);

  const observer = new ResizeObserver(() => resize(a));
  for (const el of [root, a.stageEl, $('brand'), $('views'), $('hud')]) observer.observe(el);
  let themeTimer: any;
  new MutationObserver(() => { clearTimeout(themeTimer); themeTimer = setTimeout(() => { readPalette(a); draw(a); }, 40); }).observe(document.documentElement, {attributes: true, attributeFilter: ['style', 'class', 'data-theme']});
  window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => { readPalette(a); draw(a); });
  wireHostState(a, () => resize(a));
  // Značka pro testy a prohlížečové QA: aplikace je načtená a napojená.
  root.setAttribute('data-ready', 'true');
})();
