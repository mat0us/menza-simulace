/* Rozvržení: režim kontejneru, panel se záložkami a bezpečná oblast kamery. */
import {TAB_IDS, type App, type LayoutMode} from './state';
import {animateCamera} from './motion';

export const panelOpen = (a: App) => a.shell.panel ?? a.shell.mode === 'docked';

export function readMode(a: App): LayoutMode {
  const mode = String(getComputedStyle(a.appEl)?.getPropertyValue?.('--mx-mode') || '').trim();
  return (['docked', 'overlay', 'sheet'].includes(mode) ? mode : 'docked') as LayoutMode;
}

export function syncShell(a: App) {
  const {$, shell, panelEl} = a;
  const open = panelOpen(a), dialog = shell.mode === 'overlay', label = open ? (shell.mode === 'sheet' ? 'Sbalit panel' : 'Skrýt panel') : 'Otevřít panel', toggle = $('panel-toggle');
  a.appEl.setAttribute('data-mode', shell.mode); a.appEl.setAttribute('data-panel', open ? 'open' : 'closed'); a.appEl.setAttribute('data-tab', shell.tab);
  panelEl.setAttribute('role', dialog ? 'dialog' : 'complementary');
  if (dialog) panelEl.setAttribute('aria-modal', 'false'); else panelEl.removeAttribute?.('aria-modal');
  toggle.setAttribute('aria-expanded', String(open)); toggle.setAttribute('aria-label', label); toggle.setAttribute('title', label);
  for (const t of TAB_IDS) { const on = t === shell.tab; $('tab-' + t).setAttribute('aria-selected', String(on)); $('tab-' + t).setAttribute('tabindex', on ? '0' : '-1'); $('tabpanel-' + t).hidden = !on; }
}

/** Bezpečná oblast: okraje scény, které zabírají horní lišta, spodní HUD a překryvný panel. Kamera v nich vystředí obsah; popisky se jim vyhýbají. */
export function measureLayout(a: App) {
  const {$, shell} = a;
  const none = {safe: {top: 0, right: 0, bottom: 0, left: 0}, reserved: []}, box = a.stageEl.getBoundingClientRect();
  if (![box.left, box.top, box.width, box.height].every(Number.isFinite)) return none;
  const rel = (el: HTMLElement) => { const b = el.getBoundingClientRect(); return Number.isFinite(b.left + b.top) && b.width > 0 && b.height > 0 ? {x0: b.left - box.left - 6, y0: b.top - box.top - 6, x1: b.right - box.left + 6, y1: b.bottom - box.top + 6} : null; };
  const r = {brand: rel($('brand')), views: rel($('views')), hud: rel($('hud')), legend: rel($('legend')), toggle: rel($('panel-toggle'))}, safe = {top: 0, right: 0, bottom: 0, left: 0}, mid = box.height / 2;
  for (const k of ['brand', 'views'] as const) if (r[k] && (r[k]!.y0 + r[k]!.y1) / 2 < mid) safe.top = Math.max(safe.top, r[k]!.y1 - 2);
  if (r.hud && (r.hud.y0 + r.hud.y1) / 2 > mid) safe.bottom = Math.max(safe.bottom, box.height - r.hud.y0 - 2);
  if (shell.mode === 'overlay' && panelOpen(a)) safe.right = Math.min(a.panelEl.offsetWidth || 0, box.width * .9);
  return {safe, reserved: Object.values(r).filter(Boolean)};
}

export function applyLayout(a: App, animate: boolean): boolean {
  const {shell} = a;
  const next = measureLayout(a), prev = shell.safe, moved = (['top', 'right', 'bottom', 'left'] as const).some(k => Math.abs(next.safe[k] - prev[k]) > .5);
  shell.reserved = next.reserved as any; if (!moved) return false;
  shell.safe = next.safe; if (animate) animateCamera(a, {...a.view, safe: prev}); return true;
}
