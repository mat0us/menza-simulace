/* Texty, čísla a stavy ovládacích prvků odvozené z vybraného scénáře a pohledu. */
import {CASHIER_VALUES, UI, WAVE_VALUES, type App} from './state';
import {fmt} from './format';
import {setNumber} from './numbers';
import {queueStats} from './stats';
import {drawMini} from './dock';

export function syncPresentation(a: App) {
  const {$, scenario} = a;
  for (const c of CASHIER_VALUES) $('cashier-' + c).setAttribute('aria-pressed', String($('cashiers').value === c));
  for (const w of WAVE_VALUES) $('wave-' + w).setAttribute('aria-pressed', String($('waves').value === w));
  const names = ['Tácy', 'Jídlo', 'Salát', 'Pití', 'Pokladna'], widest = Math.max(.01, ...scenario.waitParts), stats = queueStats(a);
  $('wait-parts').innerHTML = '<div class="mx-caption">Čekání obsloužených podle místa [min]</div><ul aria-label="Čekání obsloužených podle místa">' + names.map((name, i) => `<li class="mx-part"><span>${name}</span><span class="mx-bar" aria-hidden="true"><i style="width:${Math.round(scenario.waitParts[i] / widest * 100)}%"></i></span><b>${fmt(scenario.waitParts[i])}</b></li>`).join('') + '</ul>';
  setNumber(a, 'mean', scenario.wait, 2); setNumber(a, 'p95', scenario.p95, 2); setNumber(a, 'max-q1', stats.max1); setNumber(a, 'max-q2', stats.max2); setNumber(a, 'key-mean', scenario.wait, 2); setNumber(a, 'key-p95', scenario.p95, 2);
  $('goal').textContent = scenario.wait <= UI.targets[0] ? 'Splněn i cíl 3 min' : scenario.wait <= UI.targets[1] ? 'Splněn cíl 5 min' : 'Nad cílem 5 min';
  $('cashier-note').textContent = $('cashiers').value === '3s' ? '3 běžné + 1 samoobslužná · hypotetické rozšíření' : Number($('cashiers').value) <= 2 ? 'Projekt obsahuje 2 pokladní moduly.' : 'Hypotetické rozšíření nad 2 projektované moduly.';
  $('wave-note').textContent = $('waves').value === 'simultaneous' ? 'Všechna výuka končí naráz.' : 'Výuka končí po blocích v 10:50, 12:50 a 14:50.';
  drawMini(a);
}

export function syncView(a: App) {
  const {$, view} = a;
  for (const k of ['yaw', 'pitch', 'zoom'] as const) { $(k).value = view[k]; $(k + '-value').textContent = k === 'zoom' ? view[k].toLocaleString('cs-CZ', {maximumFractionDigits: 1}) + '×' : Math.round(view[k]) + '°'; }
  $('building').setAttribute('aria-pressed', String(view.campus && view.shell)); $('whole').setAttribute('aria-pressed', String(view.whole && !view.shell)); $('entrance').setAttribute('aria-pressed', String(view.entrance && !view.whole)); $('detail').setAttribute('aria-pressed', String(!view.whole && !view.entrance && view.pitch < 85));
  $('place-note').textContent = view.campus ? (view.entrance && !view.whole ? 'Venkovní vstupní schodiště. Fronta stoupá po schodech do předsíně; půdorys je z mapy, výšky a stupně jsou schematické.' : view.shell ? 'Budova X · venkovní pohled. Pro provoz uvnitř zvol Menza v řezu.' : 'Budova X · otevřený řez. Přední fasáda a střecha jsou odklopené pro sledování provozu.') : 'Přiblížený pohled na provoz · polohy osob jsou schematické.';
  $('top').setAttribute('aria-pressed', String(view.pitch >= 85));
  // Atribuce ortofota je vidět, jen když se podlaha skutečně kreslí (načtený snímek a pohled s okolím).
  $('credit').hidden = !(a.ground && view.campus);
}
