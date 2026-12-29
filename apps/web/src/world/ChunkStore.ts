import type { Scene } from '@babylonjs/core/scene';
import type { MapData, SpawnPoint } from '@ncr/shared';
import { buildChunkFragment } from './ChunkBuilder';
import type { ChunkFragment } from './ChunkBuilder';
import type { SharedMaterials } from './SharedMaterials';
import type { WorldChunkDef, WorldManifest } from './WorldManifest';

/**
 * Chunk lifecycle owner for one browser session. One fetch runs at a time and
 * at most one Ready-in-waiting chunk is built per frame, gated on frame
 * headroom. Failed requests are retried up to three times with backoff.
 */

export type ChunkState =
  | 'Unloaded'
  | 'Queued'
  | 'Fetching'
  | 'Parsed'
  | 'Building'
  | 'Ready'
  | 'Active'
  | 'Sleeping'
  | 'Evicting'
  | 'Failed';

export const MAX_FETCH_ATTEMPTS = 3;
export const RETRY_BASE_MS = 300;
/** Build freely when the rolling frame time is at or below this. */
export const BUILD_FAST_FRAME_MS = 11;
/** Minimum gap between builds on slow frames (multiplied by frame time). */
export const BUILD_SLOW_MIN_GAP_MS = 150;

export interface ChunkRecord {
  readonly def: WorldChunkDef;
  state: ChunkState;
  fragment: ChunkFragment | null;
  spawn: SpawnPoint | null;
  attempts: number;
  error: string | null;
  /** Total milliseconds spent fetching (all attempts). */
  fetchMs: number;
  /** Last build time in milliseconds. */
  buildMs: number;
  /** Last enable + glow-swap time in milliseconds. */
  activateMs: number;
  /** Epoch milliseconds of the last activation, 0 if never activated. */
  activatedAt: number;
  queuePriority: number;
  retryAt: number;
  keptBuildings: number;
  droppedBuildings: number;
  keptRoads: number;
  droppedRoads: number;
  keptParks: number;
  droppedParks: number;
}

export interface ChunkStoreOptions {
  manifest: WorldManifest;
  scene: Scene;
  materials: SharedMaterials;
}

interface InFlight {
  slug: string;
  controller: AbortController;
}

function round(value: number, decimals = 2): number {
  if (!Number.isFinite(value)) return 0;
  const factor = 10 ** decimals;
  return Math.round(value * factor) / factor;
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error);
}

function delay(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function finite(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function isMapData(value: unknown): value is MapData {
  if (!isRecord(value)) return false;
  const bounds = value.bounds;
  const spawn = value.spawn;
  if (!isRecord(bounds) || !isRecord(spawn)) return false;
  if (!finite(bounds.minX) || !finite(bounds.maxX) || !finite(bounds.minZ) || !finite(bounds.maxZ)) {
    return false;
  }
  if (!finite(spawn.x) || !finite(spawn.z)) return false;
  if (!Array.isArray(value.buildings) || !Array.isArray(value.roads) || !Array.isArray(value.parks)) {
    return false;
  }
  return true;
}

function copySpawn(spawn: SpawnPoint): SpawnPoint {
  return {
    x: spawn.x,
    z: spawn.z,
    heading: finite(spawn.heading) ? spawn.heading : 0,
  };
}

export class ChunkStore {
  readonly manifest: WorldManifest;

  private readonly scene: Scene;
  private readonly materials: SharedMaterials;
  private readonly bySlug = new Map<string, ChunkRecord>();
  private readonly mapData = new Map<string, MapData>();
  private readonly queued = new Set<string>();
  private inFlight: InFlight | null = null;
  private lastBuildAt = Number.NEGATIVE_INFINITY;
  private disposed = false;

  constructor(options: ChunkStoreOptions) {
    this.manifest = options.manifest;
    this.scene = options.scene;
    this.materials = options.materials;
    for (const def of options.manifest.chunks) {
      this.bySlug.set(def.slug, {
        def,
        state: 'Unloaded',
        fragment: null,
        spawn: null,
        attempts: 0,
        error: null,
        fetchMs: 0,
        buildMs: 0,
        activateMs: 0,
        activatedAt: 0,
        queuePriority: Number.POSITIVE_INFINITY,
        retryAt: 0,
        keptBuildings: 0,
        droppedBuildings: 0,
        keptRoads: 0,
        droppedRoads: 0,
        keptParks: 0,
        droppedParks: 0,
      });
    }
  }

  record(slug: string): ChunkRecord {
    const found = this.bySlug.get(slug);
    if (!found) throw new Error(`Unknown chunk "${slug}"`);
    return found;
  }

  /** All chunk records in manifest order. */
  records(): ChunkRecord[] {
    return this.manifest.chunks.map((def) => this.bySlug.get(def.slug)!);
  }

  /** Records that currently hold a built fragment (Ready, Active or Sleeping). */
  builtRecords(): ChunkRecord[] {
    const built: ChunkRecord[] = [];
    for (const def of this.manifest.chunks) {
      const rec = this.bySlug.get(def.slug)!;
      if (rec.fragment && (rec.state === 'Ready' || rec.state === 'Active' || rec.state === 'Sleeping')) {
        built.push(rec);
      }
    }
    return built;
  }

  /** Enqueue a chunk for background fetch/build. No-op once queued or resident. */
  request(slug: string, priority: number): boolean {
    if (this.disposed) return false;
    const rec = this.bySlug.get(slug);
    if (!rec) return false;
    if (rec.state === 'Queued') {
      if (priority < rec.queuePriority) rec.queuePriority = priority;
      return false;
    }
    if (rec.state !== 'Unloaded') return false;
    rec.state = 'Queued';
    rec.queuePriority = priority;
    rec.retryAt = 0;
    rec.attempts = 0;
    rec.error = null;
    this.queued.add(slug);
    return true;
  }

  /**
   * Per-frame pump: builds at most one parsed chunk when frame headroom allows
   * (immediately at <= 11 ms rolling frame time, otherwise at most once per
   * ~2-3 slow frames) and starts the next queued fetch.
   */
  pump(now: number, rollingFrameMs: number): void {
    if (this.disposed) return;
    if (this.canBuild(now, rollingFrameMs)) {
      const parsed = this.findParsed();
      if (parsed) this.buildRecord(parsed);
    }
    if (!this.inFlight) this.startNextFetch(now);
  }

  /** Startup path: fetch (with retries), parse and build a chunk synchronously. */
  async loadNow(slug: string): Promise<void> {
    const rec = this.bySlug.get(slug);
    if (!rec) throw new Error(`Unknown chunk "${slug}"`);
    this.queued.delete(slug);
    for (let attempt = 1; attempt <= MAX_FETCH_ATTEMPTS; attempt++) {
      rec.attempts = attempt;
      rec.state = 'Fetching';
      const controller = new AbortController();
      this.inFlight = { slug, controller };
      const startedAt = performance.now();
      let data: MapData;
      try {
        data = await this.fetchMap(rec.def, controller.signal);
      } catch (error) {
        rec.fetchMs = round(rec.fetchMs + (performance.now() - startedAt));
        if (this.inFlight?.controller === controller) this.inFlight = null;
        rec.error = errorMessage(error);
        if (attempt >= MAX_FETCH_ATTEMPTS) {
          rec.state = 'Failed';
          throw new Error(`Failed to load "${slug}": ${rec.error}`);
        }
        rec.state = 'Fetching';
        await delay(RETRY_BASE_MS * 2 ** (attempt - 1));
        continue;
      }
      rec.fetchMs = round(rec.fetchMs + (performance.now() - startedAt));
      if (this.inFlight?.controller === controller) this.inFlight = null;
      rec.spawn = copySpawn(data.spawn);
      this.mapData.set(slug, data);
      rec.state = 'Parsed';
      const builtState = this.buildRecord(rec);
      if (builtState !== 'Ready') {
        throw new Error(`Failed to build "${slug}": ${rec.error ?? 'unknown build error'}`);
      }
      return;
    }
  }

  /** Enable the built meshes of a chunk and mark it Active. */
  activate(slug: string): ChunkFragment | null {
    const rec = this.bySlug.get(slug);
    if (!rec) return null;
    if (rec.state === 'Active') return rec.fragment;
    if (rec.state !== 'Ready' && rec.state !== 'Sleeping') return null;
    if (!rec.fragment) return null;
    const startedAt = performance.now();
    rec.fragment.setEnabled(true);
    rec.state = 'Active';
    rec.activatedAt = Date.now();
    rec.activateMs = round(performance.now() - startedAt);
    return rec.fragment;
  }

  /** Disable meshes but keep the fragment resident and built. */
  deactivate(slug: string): void {
    const rec = this.bySlug.get(slug);
    if (!rec || rec.state !== 'Active' || !rec.fragment) return;
    rec.fragment.setEnabled(false);
    rec.state = 'Sleeping';
  }

  /** Abort any fetch and dispose the fragment, returning the chunk to Unloaded. */
  evict(slug: string): void {
    const rec = this.bySlug.get(slug);
    if (!rec) return;
    if (this.inFlight?.slug === slug) {
      this.inFlight.controller.abort();
      this.inFlight = null;
    }
    this.queued.delete(slug);
    if (rec.state === 'Unloaded' && !rec.fragment) return;
    rec.state = 'Evicting';
    rec.fragment?.dispose();
    rec.fragment = null;
    this.mapData.delete(slug);
    rec.keptBuildings = 0;
    rec.droppedBuildings = 0;
    rec.keptRoads = 0;
    rec.droppedRoads = 0;
    rec.keptParks = 0;
    rec.droppedParks = 0;
    rec.queuePriority = Number.POSITIVE_INFINITY;
    rec.retryAt = 0;
    rec.attempts = 0;
    rec.state = 'Unloaded';
  }

  dispose(): void {
    this.disposed = true;
    if (this.inFlight) {
      this.inFlight.controller.abort();
      this.inFlight = null;
    }
    this.queued.clear();
    for (const rec of this.bySlug.values()) {
      rec.fragment?.dispose();
      rec.fragment = null;
      rec.state = 'Unloaded';
    }
    this.mapData.clear();
  }

  private canBuild(now: number, rollingFrameMs: number): boolean {
    if (rollingFrameMs <= BUILD_FAST_FRAME_MS) return true;
    const gap = Math.max(rollingFrameMs * 2, BUILD_SLOW_MIN_GAP_MS);
    return now - this.lastBuildAt >= gap;
  }

  private findParsed(): ChunkRecord | null {
    for (const def of this.manifest.chunks) {
      const rec = this.bySlug.get(def.slug)!;
      if (rec.state === 'Parsed') return rec;
    }
    return null;
  }

  private startNextFetch(now: number): void {
    let best: ChunkRecord | null = null;
    for (const slug of [...this.queued]) {
      const rec = this.bySlug.get(slug)!;
      if (rec.state !== 'Queued') {
        this.queued.delete(slug);
        continue;
      }
      if (rec.retryAt > now) continue;
      if (!best || rec.queuePriority < best.queuePriority) best = rec;
    }
    if (!best) return;
    this.queued.delete(best.def.slug);
    void this.fetchRecord(best);
  }

  private async fetchRecord(rec: ChunkRecord): Promise<void> {
    const slug = rec.def.slug;
    rec.state = 'Fetching';
    rec.attempts++;
    rec.error = null;
    const controller = new AbortController();
    this.inFlight = { slug, controller };
    const startedAt = performance.now();
    try {
      const data = await this.fetchMap(rec.def, controller.signal);
      if (controller.signal.aborted || rec.state !== 'Fetching') return;
      rec.fetchMs = round(rec.fetchMs + (performance.now() - startedAt));
      rec.spawn = copySpawn(data.spawn);
      this.mapData.set(slug, data);
      rec.state = 'Parsed';
    } catch (error) {
      if (controller.signal.aborted || rec.state !== 'Fetching') return;
      rec.fetchMs = round(rec.fetchMs + (performance.now() - startedAt));
      rec.error = errorMessage(error);
      if (rec.attempts < MAX_FETCH_ATTEMPTS) {
        rec.state = 'Queued';
        rec.retryAt = performance.now() + RETRY_BASE_MS * 2 ** (rec.attempts - 1);
        this.queued.add(slug);
      } else {
        rec.state = 'Failed';
      }
    } finally {
      if (this.inFlight?.controller === controller) this.inFlight = null;
    }
  }

  private buildRecord(rec: ChunkRecord): ChunkState {
    const slug = rec.def.slug;
    const data = this.mapData.get(slug);
    this.mapData.delete(slug);
    if (!data) {
      rec.state = 'Failed';
      rec.error = 'map data missing before build';
      this.lastBuildAt = performance.now();
      return rec.state;
    }
    rec.state = 'Building';
    const startedAt = performance.now();
    try {
      const fragment = buildChunkFragment(this.scene, this.materials, this.manifest, rec.def, data);
      // Ready chunks stay disabled until the director activates them.
      fragment.setEnabled(false);
      rec.fragment?.dispose();
      rec.fragment = fragment;
      rec.buildMs = round(performance.now() - startedAt);
      rec.keptBuildings = fragment.stats.keptBuildings;
      rec.droppedBuildings = fragment.stats.droppedBuildings;
      rec.keptRoads = fragment.stats.keptRoads;
      rec.droppedRoads = fragment.stats.droppedRoads;
      rec.keptParks = fragment.stats.keptParks;
      rec.droppedParks = fragment.stats.droppedParks;
      rec.error = null;
      rec.state = 'Ready';
    } catch (error) {
      rec.fragment?.dispose();
      rec.fragment = null;
      rec.error = errorMessage(error);
      rec.state = 'Failed';
    } finally {
      this.lastBuildAt = performance.now();
    }
    return rec.state;
  }

  private async fetchMap(def: WorldChunkDef, signal: AbortSignal): Promise<MapData> {
    const url = `${this.manifest.mapsBaseUrl}${def.map}`;
    const response = await fetch(url, { signal });
    if (!response.ok) {
      throw new Error(`Map request failed (${response.status} ${response.statusText}): ${url}`);
    }
    const raw: unknown = await response.json();
    if (!isMapData(raw)) {
      throw new Error(`Map data at ${url} is missing required fields`);
    }
    return raw;
  }
}
