/* Typy datového kontraktu (`vysledky/prubehy.json` po dekódování v replay.ts) a sdílených struktur stránky.
 * Tvar odpovídá `viz/build.py` (UPSTREAM_COLUMNS, PAYMENT_COLUMNS). Geometrie budovy je zatím volněji typovaná. */

/** Jeden strávník: `[arrival]` = odmítnutý, jinak 15 časů a indexů (viz `decode` v replay.ts). */
export type PersonRecord = number[];

export interface Scenario {
  cashiers: number;
  selfCheckouts: number;
  trayStations: number;
  waitParts: number[];
  day: string;
  horizon: number;
  start: number;
  end: number;
  wait: number;
  p95: number;
  served: number;
  balked: number;
  records: PersonRecord[];
  /** Jen v surovém kontraktu, `decode` je odstraní. */
  upstream?: string;
  payments?: number[][];
}

export interface OpeningHours {
  label: string;
  open: number;
  close: number;
}

/** Letecké ortofoto jako podlaha terénu; `rect` = [x0, x1, z0, z1] v místních metrech scény. */
export interface GroundTexture {
  image: string;
  rect: [number, number, number, number];
  pixels: [number, number];
  attribution: string;
  licence: string;
  licenceName: string;
  retrieved: string;
  note: string;
}

export interface Dataset {
  seed: number;
  peakHorizon: number;
  arrivalStart: number;
  demandNote: string;
  networkNote: string;
  populationSource: string;
  populationStudies: number | null;
  defaultDay: string;
  openingHours: Record<string, OpeningHours>;
  hoursSource: string;
  hoursChecked: string;
  linePlaces: number;
  balkLimit: number | null;
  status: string;
  scenarios: Record<string, Scenario>;
  upstreams?: Record<string, number[][]>;
  timeEncoding?: string;
  defaultTrays: number;
  trayOptions: number[];
  foodNames: string[];
  saladPlaces: number;
  drinkPlaces: number;
  rooms: Record<string, number[][]>;
  architecture: Record<string, any>;
  layout: Record<string, any>;
}

/** Obálka z build.py: gzip + base64. */
export interface EncodedDataset {
  encoding: 'gzip-base64';
  payload: string;
}

export type Rgb = number[];

export interface Palette {
  bg: Rgb; fg: Rgb; green: Rgb; timber: Rgb; grass: Rgb; glass: Rgb;
  line: Rgb; cash: Rgb; lost: Rgb; done: Rgb;
  font: number; fontFamily: string;
}

export interface Insets { top: number; right: number; bottom: number; left: number }
export interface Box { x0: number; y0: number; x1: number; y1: number }

/** Pohled kamery; `panX/panY` jsou volitelné (starší uložení je nemají). */
export interface View {
  yaw: number; pitch: number; zoom: number;
  whole: boolean; entrance: boolean; campus: boolean; shell: boolean;
  panX?: number; panY?: number;
}
