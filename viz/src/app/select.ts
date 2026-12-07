/* Výběr scénáře podle ovládacích prvků. */
import * as R from '../replay';
import {api as M} from '../scene/space';
import {draw} from './draw';
import {fmt} from './format';
import {stop} from './player';
import {syncPresentation, syncView} from './presentation';
import {readPalette} from './theme';
import type {App} from './state';

export function select(a: App, announce = true) {
  const {$, data} = a;
  stop(a);
  a.scenario = data.scenarios[`${$('day').value}:${$('cashiers').value}_${$('waves').value}_${Number($('balk').checked)}_t${$('trays').value}`];
  const {scenario} = a;
  a.time = Math.min(a.time, scenario.end);
  a.cache = {people: new Map(), paths: M.pathfinder(data, scenario), ground: a.ground}; readPalette(a);
  $('time').min = scenario.start; $('time').max = scenario.end;
  $('duration').textContent = `Otevření ${R.clock(data, scenario, 0)} · zavření ${R.clock(data, scenario, scenario.horizon)} · konec přehrávání ${R.clock(data, scenario, scenario.end)} · seed ${data.seed}`;
  $('balk-label').textContent = `Odmítání při ${data.balkLimit} čekajících před tácy`;
  $('result').textContent = `Celodenní běh: průměrné čekání ${fmt(scenario.wait)} min · P95 ${fmt(scenario.p95)} min · ilustrační vstupy`;
  if (announce) $('announcement').textContent = 'Varianta změněna. ' + $('result').textContent;
  syncPresentation(a); syncView(a); draw(a);
}
