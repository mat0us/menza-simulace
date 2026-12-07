/* Napojení ovládacích prvků a gest kamery na funkce aplikace. */
import {api as M} from '../scene/space';
import {changeView} from './camera';
import {draw} from './draw';
import {setPanel} from './layout';
import {cancelCameraMotion} from './motion';
import {restore, save} from './persistence';
import {togglePlay, stop} from './player';
import {syncView} from './presentation';
import {panelOpen, syncShell} from './shell';
import {select} from './select';
import {CASHIER_VALUES, TAB_IDS, WAVE_VALUES, type App} from './state';

/** Odpovídá tlačítkům „Pohled kamery“; výchozí natočení a sklon jsou jedním místem pravdy. */
const VIEWS = {
  entrance: {yaw: -22, pitch: 48, zoom: 1, whole: false, entrance: true, campus: true, shell: false},
  detail: {yaw: -22, pitch: 48, zoom: 1, whole: false, entrance: false},
  building: {yaw: -22, pitch: 32, zoom: 1, whole: true, entrance: false, campus: true, shell: true},
  whole: {yaw: -22, pitch: 48, zoom: 1, whole: true, entrance: false, campus: true, shell: false},
} as const;

export function wireControls(a: App) {
  const {$, canvas} = a;
  for (const k of ['day', 'cashiers', 'waves', 'balk', 'trays']) $(k).addEventListener('change', () => { select(a); save(a); });
  $('time').addEventListener('input', () => { stop(a); a.time = Number($('time').value); a.cache.people = new Map(); draw(a); });
  $('time').addEventListener('change', () => { save(a); $('announcement').textContent = canvas.getAttribute('aria-label'); });
  $('speed').addEventListener('change', () => save(a));
  $('play').addEventListener('click', () => togglePlay(a));
  // Rozdělení konců výuky a počtu pokladen jsou tlačítka nad skrytými <select>.
  for (const [group, values, control] of [['cashier', CASHIER_VALUES, 'cashiers'], ['wave', WAVE_VALUES, 'waves']] as const)
    for (const value of values) $(group + '-' + value).addEventListener('click', () => { $(control).value = value; select(a); save(a); });
}

export function wireCamera(a: App) {
  const {$, canvas} = a;
  for (const k of ['yaw', 'pitch', 'zoom'] as const) {
    $(k).addEventListener('input', () => { cancelCameraMotion(a); a.view[k] = Number($(k).value); syncView(a); draw(a); });
    $(k).addEventListener('change', () => save(a));
  }
  for (const name of ['entrance', 'detail', 'building', 'whole'] as const) $(name).addEventListener('click', () => changeView(a, {...VIEWS[name]} as any));
  $('top').addEventListener('click', () => changeView(a, {...a.view, pitch: 89, yaw: 0, zoom: 1, panX: 0, panY: 0, shell: false}));
  canvas.addEventListener('contextmenu', e => e.preventDefault());
  canvas.addEventListener('pointerdown', e => {
    if (e.pointerType === 'touch') return;
    cancelCameraMotion(a);
    a.drag = {x: e.clientX, y: e.clientY, yaw: a.view.yaw, pitch: a.view.pitch, panX: a.view.panX || 0, panY: a.view.panY || 0, pan: e.shiftKey || e.button === 1 || e.button === 2};
    canvas.setPointerCapture(e.pointerId); canvas.classList.add('dragging');
  });
  canvas.addEventListener('pointermove', e => {
    const {drag, view} = a;
    if (!drag) return;
    if (drag.pan) { view.panX = drag.panX + e.clientX - drag.x; view.panY = drag.panY + e.clientY - drag.y; }
    else { view.yaw = ((drag.yaw + (e.clientX - drag.x) * .5 + 540) % 360) - 180; view.pitch = M.clamp(drag.pitch - (e.clientY - drag.y) * .3, 20, 89); }
    syncView(a); draw(a);
  });
  const endDrag = () => { if (!a.drag) return; a.drag = null; canvas.classList.remove('dragging'); save(a); };
  canvas.addEventListener('pointerup', endDrag); canvas.addEventListener('pointercancel', endDrag);
  canvas.addEventListener('wheel', e => {
    e.preventDefault(); cancelCameraMotion(a);
    const {view, shell} = a, before = view.zoom, after = M.clamp(before * Math.exp(-e.deltaY * .001), .6, 5), box = canvas.getBoundingClientRect(), sf = shell.safe;
    const mx = e.clientX - box.left - (sf.left + (a.width - sf.left - sf.right) / 2), my = e.clientY - box.top - (sf.top + (a.height - sf.top - sf.bottom) / 2);
    // Bod pod kurzorem zůstává na místě: posun se přepočítá společně s měřítkem.
    view.panX = mx - (mx - (view.panX || 0)) * after / before; view.panY = my - (my - (view.panY || 0)) * after / before; view.zoom = after;
    if (after <= 1.001 && before > after) { view.panX *= .6; view.panY *= .6; }
    syncView(a); draw(a); clearTimeout((canvas as any).saveTimer); (canvas as any).saveTimer = setTimeout(() => save(a), 200);
  }, {passive: false});
}

export function wirePanel(a: App) {
  const {$, shell, root} = a;
  for (const t of TAB_IDS) $('tab-' + t).addEventListener('click', () => { shell.tab = t; syncShell(a); save(a); });
  // ARIA tabs: šipky, Home a End přesouvají výběr i fokus.
  $('tabs').addEventListener('keydown', (e: KeyboardEvent) => {
    const i = TAB_IDS.indexOf(shell.tab as any), to = ({ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: TAB_IDS.length - 1} as Record<string, number>)[e.key];
    if (to === undefined) return;
    e.preventDefault(); shell.tab = TAB_IDS[(to + TAB_IDS.length) % TAB_IDS.length]; syncShell(a); $('tab-' + shell.tab).focus?.(); save(a);
  });
  $('panel-toggle').addEventListener('click', () => { const open = !panelOpen(a); setPanel(a, open); if (open && shell.mode === 'overlay') $('tab-' + shell.tab).focus?.(); });
  root.addEventListener('keydown', e => {
    if (e.key === 'Escape' && shell.mode === 'overlay' && panelOpen(a)) { e.preventDefault(); setPanel(a, false); $('panel-toggle').focus?.(); }
  });
}

/** Stav vrácený hostitelem (jiná instance nebo opožděné potvrzení) znovu vybere scénář, jen když nejde o vlastní uložení. */
export function wireHostState(a: App, resize: () => void) {
  window.addEventListener('openai:set_globals', ((e: CustomEvent) => {
    const saved = e.detail?.globals?.widgetState;
    if (!saved || saved.privateContent?.source === a.stateSource) return;
    const key = JSON.stringify(saved);
    if (key === a.lastRestoredState) return;
    if (restore(a, saved)) { a.lastRestoredState = key; select(a, false); resize(); }
  }) as EventListener);
}
