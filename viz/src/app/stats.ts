/* Průběh front pro mini graf: vzorky počtu čekajících z událostí SimPy (jen prezentace, hodnoty se nemění). */
import type {Scenario} from '../types';
import type {App, QueueStats} from './state';

/** Největší počet současně čekajících mezi sloupci `start` a `end` záznamu. */
export function peakQueue(scenario: Scenario, start: number, end: number): number {
  const events = new Map<number, number>();
  for (const r of scenario.records) if (r.length > 1 && r[end] > r[start]) {
    events.set(r[start], (events.get(r[start]) || 0) + 1);
    events.set(r[end], (events.get(r[end]) || 0) - 1);
  }
  let count = 0, max = 0;
  for (const [, delta] of [...events].sort((x, y) => x[0] - y[0])) { count += delta; max = Math.max(max, count); }
  return max;
}

export function queueStats(a: App): QueueStats {
  const {scenario} = a;
  let stats = a.statsCache.get(scenario);
  if (stats) return stats;
  const N = 120, span = scenario.end - scenario.start, times = Array.from({length: N + 1}, (_, i) => scenario.start + span * i / N);
  const series = (from: number, to: number) => {
    const starts: number[] = [], ends: number[] = [];
    for (const r of scenario.records) if (r.length > 1 && r[to] > r[from]) { starts.push(r[from]); ends.push(r[to]); }
    starts.sort((x, y) => x - y); ends.sort((x, y) => x - y);
    let i = 0, j = 0;
    return times.map(t => { while (i < starts.length && starts[i] <= t) i++; while (j < ends.length && ends[j] <= t) j++; return i - j; });
  };
  stats = {q1: series(0, 1), q2: series(2, 3), max1: peakQueue(scenario, 0, 1), max2: peakQueue(scenario, 2, 3)};
  a.statsCache.set(scenario, stats);
  return stats;
}
