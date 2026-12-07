/* Spodní lišta: graf front s časovou osou. */
import * as R from '../replay';
import {queueStats} from './stats';
import type {App} from './state';

/** Hodinové značky pod grafem; poloha odpovídá časové ose posuvníku. */
export function drawAxis(a: App) {
  const {scenario, data} = a;
  const span = scenario.end - scenario.start, open = data.openingHours[scenario.day].open, labels: [number, string][] = [[scenario.start, R.clock(data, scenario, scenario.start)]];
  for (let m = Math.ceil((open + scenario.start) / 60) * 60; m < open + scenario.end; m += 60) {
    const at = m - open;
    if ((at - scenario.start) / span > .07 && (scenario.end - at) / span > .07) labels.push([at, R.clock(data, scenario, at)]);
  }
  labels.push([scenario.end, R.clock(data, scenario, scenario.end)]);
  a.$('axis').innerHTML = labels.map(([at, text]) => `<span style="left:${((at - scenario.start) / span * 100).toFixed(2)}%">${text}</span>`).join('');
}

export function drawMini(a: App) {
  const {$} = a, stats = queueStats(a), top = Math.max(1, ...stats.q1, ...stats.q2);
  const path = (values: number[]) => values.map((v, i) => `${i ? 'L' : 'M'}${(i / (values.length - 1) * 200).toFixed(2)} ${(34 - v / top * 32).toFixed(2)}`).join('');
  $('mini-q1').setAttribute('d', path(stats.q1)); $('mini-q2').setAttribute('d', path(stats.q2)); $('mini-a1').setAttribute('d', path(stats.q1) + 'L200 35L0 35Z'); drawAxis(a);
  $('mini').setAttribute('aria-label', `Průběh front během přehrávání: fronta na tácy (plná čára) nejvýše ${stats.max1} osob, fronta k platbě (přerušovaná čára) nejvýše ${stats.max2} osob. Svislá čára označuje aktuální čas.`);
}
