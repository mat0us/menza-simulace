export const fmt = (n: number) => n.toLocaleString('cs-CZ', {minimumFractionDigits: 2, maximumFractionDigits: 2});

/** Čas od otevření jako mm:ss (bez znaménka). */
export function elapsed(at: number): string {
  const seconds = Math.floor(Math.abs(at) * 60);
  return `${String(Math.floor(seconds / 60)).padStart(2, '0')}:${String(seconds % 60).padStart(2, '0')}`;
}
