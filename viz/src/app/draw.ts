/* Jeden snímek scény a od něj odvozené texty (hodiny, počty, popis plátna). */
import * as R from '../replay';
import {api as M} from '../scene/space';
import {elapsed} from './format';
import type {App} from './state';

export function draw(a: App, dt = 0) {
  const {$, canvas, scenario, time, data} = a;
  const renderView = {...a.view, safe: a.shell.safe, reserved: a.shell.reserved, ...(a.cameraMotion ? {transition: {from: a.cameraMotion.from, progress: a.cameraMotion.progress}} : {})};
  const r = M.draw(a.ctx, a.width, a.height, data, scenario, time, renderView, a.palette, a.cache, a.reduced ? 0 : dt), s = r.state;
  for (const k of ['q1', 'q2', 'done', 'lost']) $(k).textContent = Array.isArray(s[k]) ? s[k].length : s[k];
  $('stair-count').textContent = r.placement.stairCount; $('relative').textContent = elapsed(time) + (time < 0 ? ' do otevření' : ' od otevření');
  $('clock').textContent = R.clock(data, scenario, time, true); $('time').value = time;
  $('hud-time').textContent = $('clock').textContent.slice(0, 5); $('hud-lost').textContent = s.lost; $('key-lost').textContent = s.lost;
  const cursor = ((time - scenario.start) / (scenario.end - scenario.start) * 200).toFixed(2); $('mini-cursor').setAttribute('x1', cursor); $('mini-cursor').setAttribute('x2', cursor);
  $('time').setAttribute('aria-valuetext', $('clock').textContent); $('phase').textContent = R.phase(scenario, time);
  const hidden = r.placement.hiddenLine + r.placement.hiddenCash;
  $('overflow').textContent = hidden ? `1 postava = 1 člověk · mimo kresbu ${r.placement.hiddenLine} u výdeje a ${r.placement.hiddenCash} u platby` : '1 postava = 1 člověk · fronty a přesuny schematicky';
  canvas.setAttribute('aria-label', `Čas ${$('clock').textContent}. ${$('phase').textContent}. Přišlo ${s.arrived}, fronta na tácy ${s.q1.length}, z toho na schodech ${r.placement.stairCount}, u pokladen ${s.q2.length}, zaplatilo ${s.done}, odmítnuto ${s.lost}. ${hidden} čekajících mimo kresbu.`);
}
