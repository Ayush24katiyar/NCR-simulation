/** Shape of window.__NCR_DEBUG__, refreshed roughly twice a second for smoke tests. */
export interface NcrDebugSnapshot {
  fps: number;
  frameMs: number;
  preset: number;
  presetName: string;
  speedKmh: number;
  x: number;
  z: number;
  buildings: number;
  roads: number;
  traffic: number;
  drawCalls: number;
}
