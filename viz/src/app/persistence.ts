/* Ukládání a obnova voleb přes `window.openai.widgetState` (verze 4; čte i verze 1–3). */
import {api as M} from '../scene/space';
import {TAB_IDS, CASHIER_VALUES, WAVE_VALUES, type App} from './state';
import {syncShell} from './shell';

export function save(a: App) {
  const {$, view, shell, data} = a;
  const modelContent = {den: $('day').value, pokladny: $('cashiers').value, tacy: Number($('trays').value), vlny: $('waves').value, odmitani: $('balk').checked, cas_min: Math.round(a.time * 100) / 100, seed: data.seed};
  (window as any).openai?.setWidgetState?.({modelContent, privateContent: {view: {...view}, speed: $('speed').value, ui: {tab: shell.tab, panel: shell.panel}, version: 4, source: a.stateSource, revision: ++a.stateRevision}})?.catch(() => {});
}

export function restore(a: App, state: any): boolean {
  const {$, data, shell, view} = a;
  const m = state?.modelContent, p = state?.privateContent;
  if (!m) return false;
  $('day').value = Object.hasOwn(data.openingHours, m.den) ? m.den : data.defaultDay;
  if ((CASHIER_VALUES as readonly string[]).includes(m.pokladny)) $('cashiers').value = m.pokladny;
  $('trays').value = String(data.trayOptions.includes(m.tacy) ? m.tacy : data.defaultTrays);
  if ((WAVE_VALUES as readonly string[]).includes(m.vlny)) $('waves').value = m.vlny;
  if (typeof m.odmitani === 'boolean') $('balk').checked = m.odmitani;
  if (Number.isFinite(m.cas_min)) a.time = Math.max(data.arrivalStart, m.cas_min);
  if (p?.version >= 1 && p?.version <= 4) {
    if (['1', '3', '6', '12'].includes(p.speed)) $('speed').value = p.speed;
    if (p.ui) { if ((TAB_IDS as readonly string[]).includes(p.ui.tab)) shell.tab = p.ui.tab; if (typeof p.ui.panel === 'boolean' || p.ui.panel === null) shell.panel = p.ui.panel; }
    if (p.view) {
      for (const [k, lo, hi] of [['yaw', -180, 180], ['pitch', 20, 89], ['zoom', .6, 5]] as const) if (Number.isFinite(p.view[k])) view[k] = M.clamp(p.view[k], lo, hi);
      view.whole = p.view.whole === true; view.entrance = p.view.entrance === true; view.campus = p.view.campus === true; view.shell = view.campus && p.view.shell === true;
      // Starší uložení (verze 1–2) neznají okolí: „celá jídelna“ odpovídá dnešnímu řezu s okolím, ostatní pohledy zůstávají.
      if (p.version < 4 && (view.whole || view.entrance)) { view.campus = true; view.shell = false; }
    }
  }
  syncShell(a); return true;
}
