import {UI, type App} from './state';

/** Číslo v panelu; při změně se krátce dopočítá (kromě reduced motion). */
export function setNumber(a: App, key: string, value: number, decimals = 0) {
  const el = a.$(key), format = (n: number) => n.toLocaleString('cs-CZ', {minimumFractionDigits: decimals, maximumFractionDigits: decimals}), old = el.displayValue;
  cancelAnimationFrame(a.numberFrames.get(key)!);
  el.displayValue = value;
  if (a.reduced || !el.animate || !Number.isFinite(old) || old === value) { el.textContent = format(value); return; }
  const start = performance.now();
  const tick = (now: number) => {
    const k = Math.min(1, (now - start) / UI.motion);
    el.textContent = format(old + (value - old) * (1 - (1 - k) ** 3));
    if (k < 1) a.numberFrames.set(key, requestAnimationFrame(tick));
  };
  a.numberFrames.set(key, requestAnimationFrame(tick));
}
