/** Shapes of the debug snapshots published on window for smoke/acceptance checks. */

export interface NcrDebugSnapshot {
  fps: number;
  frameMs: number;
  preset: number;
  presetName: string;
  speedKmh: number;
  speedMs: number;
  x: number;
  z: number;
  buildings: number;
  roads: number;
  traffic: number;
  vehicles: number;
  chunk: string | null;
  drawCalls: number;
  activeChunks: string[];
}

export interface WorldChunkDebug {
  state: string;
  active: boolean;
  resident: boolean;
  fetchMs: number;
  buildMs: number;
  activateMs: number;
  /** Epoch milliseconds of the last activation, or null if never activated. */
  activatedAt: number | null;
  keptBuildings: number;
  droppedBuildings: number;
  keptRoads: number;
  droppedRoads: number;
  keptParks: number;
  droppedParks: number;
  attempts: number;
  error: string | null;
}

export interface NcrWorldDebug {
  currentSlug: string | null;
  startSlug: string;
  player: { x: number; z: number; speed: number; heading: number };
  chunks: Record<string, WorldChunkDebug>;
  activeChunks: string[];
  /** Resident chunks with built meshes (Ready, Active or Sleeping). */
  readyChunks: string[];
  residentCount: number;
  residentSlugs: string[];
  drawCalls: number;
  fps: number;
  frameMs: number;
  frameMsP95: number;
  preset: number;
  presetName: string;
  vehicles: number;
  shadowChunks: string[];
  glowChunk: string | null;
}
