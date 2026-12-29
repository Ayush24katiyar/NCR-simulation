/// <reference types="vite/client" />
import type { NcrDebugSnapshot, NcrWorldDebug } from './types';

declare global {
  interface Window {
    /** True once the start chunk is active and the first frame has been rendered. */
    __NCR_READY__?: boolean;
    /** Basic snapshot kept for compatibility, refreshed with the world debug state. */
    __NCR_DEBUG__?: NcrDebugSnapshot;
    /** Streaming/world snapshot refreshed at >= 4 Hz. */
    __NCR_WORLD_DEBUG__?: NcrWorldDebug;
    /** Cycle/set the environment preset by index (0..3); returns the applied index. */
    __NCR_SET_PRESET__?: (index: number) => number;
    /** Debug teleport of the marker to world coordinates (bypasses the frontier). */
    __NCR_TELEPORT__?: (x: number, z: number) => void;
    /** Debug teleport to a chunk's spawn (worldOffset + map spawn); resolves once moved. */
    __NCR_GOTO_CHUNK__?: (slug: string) => Promise<void>;
    /** Override the marker speed in m/s (keys 1/2/3 restore presets); returns the applied value. */
    __NCR_SET_SPEED__?: (metersPerSecond: number) => number;
  }
}

export {};
