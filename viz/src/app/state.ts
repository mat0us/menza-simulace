/* Sdílený stav stránky. Funkce v ostatních modulech dostávají objekt `App` jako argument; žádné globály. */
import type {Box, Dataset, Insets, Palette, Scenario, View} from '../types';

/** Prezentační konstanty; žádné nové události ani změny údajů SimPy. */
export const UI = {motion: 240, targets: [3, 5]} as const;
export const TAB_IDS = ['results', 'scenario', 'sources'] as const;
export const CASHIER_VALUES = ['1', '2', '3', '4', '5', '3s'] as const;
export const WAVE_VALUES = ['staggered', 'simultaneous'] as const;

export type LayoutMode = 'docked' | 'overlay' | 'sheet';

/** Rozvržení aplikace: režim plyne z kontejneru přes CSS `--mx-mode`; panel a záložka se ukládají do widgetState. */
export interface Shell {
  mode: LayoutMode;
  tab: string;
  panel: boolean | null;
  safe: Insets;
  reserved: Box[];
}

export interface CameraMotion {
  from: any;
  progress: number;
}

export interface Drag {
  x: number; y: number; yaw: number; pitch: number; panX: number; panY: number; pan: boolean;
}

export interface QueueStats {
  q1: number[]; q2: number[]; max1: number; max2: number;
}

export interface SceneCache {
  people?: Map<any, any>;
  paths?: any;
  meshes?: any;
  /** Načtené ortofoto (podlaha terénu); chybí-li, scéna ho nekreslí. */
  ground?: CanvasImageSource | null;
}

export interface App {
  root: HTMLElement;
  /** Prvek stránky podle klíče (`#space-<klíč>`). */
  $: (key: string) => any;
  data: Dataset;
  canvas: HTMLCanvasElement;
  ctx: CanvasRenderingContext2D;
  appEl: HTMLElement;
  stageEl: HTMLElement;
  panelEl: HTMLElement;
  motionMedia: MediaQueryList;
  statsCache: WeakMap<Scenario, QueueStats>;
  numberFrames: Map<string, number>;
  /** Host po uložení vrací stejný stav událostí set_globals, někdy se zpožděním; podle zdroje poznáme vlastní potvrzení. */
  stateSource: string;
  // --- měnitelný stav ---
  time: number;
  playing: boolean;
  frame: number;
  last: number;
  width: number;
  height: number;
  scenario: Scenario;
  palette: Palette;
  cache: SceneCache;
  ground: HTMLImageElement | null;
  drag: Drag | null;
  cameraMotion: CameraMotion | null;
  cameraFrame: number;
  view: View;
  shell: Shell;
  reduced: boolean;
  stateRevision: number;
  lastRestoredState: string | null;
}

export function createApp(root: HTMLElement, data: Dataset): App {
  const $ = (key: string) => root.querySelector('#space-' + key) as any;
  const canvas = $('canvas') as HTMLCanvasElement;
  const motionMedia = window.matchMedia('(prefers-reduced-motion: reduce)');
  return {
    root, $, data, canvas, ctx: canvas.getContext('2d')!,
    appEl: $('app'), stageEl: $('stage'), panelEl: $('panel'),
    motionMedia, statsCache: new WeakMap(), numberFrames: new Map(),
    stateSource: `menza-3d-${Date.now().toString(36)}-${Math.random().toString(36).slice(2)}`,
    time: data.arrivalStart, playing: false, frame: 0, last: 0, width: 736, height: 490,
    scenario: undefined as unknown as Scenario, palette: undefined as unknown as Palette, cache: {}, ground: null, drag: null,
    cameraMotion: null, cameraFrame: 0,
    view: {yaw: -22, pitch: 48, zoom: 1, whole: true, entrance: false, campus: true, shell: false},
    shell: {mode: 'docked', tab: 'results', panel: null, safe: {top: 0, right: 0, bottom: 0, left: 0}, reserved: []},
    reduced: motionMedia.matches, stateRevision: 0, lastRestoredState: null,
  };
}
