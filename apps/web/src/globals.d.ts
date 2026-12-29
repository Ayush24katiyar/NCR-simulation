/// <reference types="vite/client" />
import type { NcrDebugSnapshot } from './types';

declare global {
  interface Window {
    /** True once the map is built and at least one frame has been rendered. */
    __NCR_READY__?: boolean;
    /** Rolling perf/state readout refreshed every ~500 ms. */
    __NCR_DEBUG__?: NcrDebugSnapshot;
    /** Cycle/set the environment preset by index (0..3); returns the applied index. */
    __NCR_SET_PRESET__?: (index: number) => number;
  }
}

export {};
