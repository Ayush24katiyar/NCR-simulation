import {
  DebugMarker,
  SHIFT_MULTIPLIER,
} from '../features/debug/DebugMarker';
import type { SpeedLevel } from '../features/debug/DebugMarker';
import { Hud } from '../features/hud';
import { Input } from '../platform/input';
import type { NcrDebugSnapshot, NcrWorldDebug, WorldChunkDebug } from '../types';
import { ChunkStore } from '../world/ChunkStore';
import {
  DEFAULT_PRESET_INDEX,
  ENVIRONMENT_PRESETS,
  Environment,
} from '../world/Environment';
import { SceneController } from '../world/SceneController';
import { SharedMaterials } from '../world/SharedMaterials';
import { StreamingDirector } from '../world/StreamingDirector';
import {
  DEFAULT_START_SLUG,
  loadWorldManifest,
  localToWorld,
} from '../world/WorldManifest';
import type { WorldManifest } from '../world/WorldManifest';

export interface AppOptions {
  canvas: HTMLCanvasElement;
  hudRoot: HTMLElement;
  /** Called once after the first frame has been rendered and __NCR_READY__ is set. */
  onFirstFrame?: () => void;
  /** Loading overlay detail text while startup work is in progress. */
  onProgress?: (detail: string) => void;
}

const DEBUG_INTERVAL_MS = 250;
const HUD_INTERVAL_MS = 150;
const ROLLING_WINDOW = 90;
/** How long the camera stays user-controlled after the last orbit drag. */
const DRAG_RESUME_MS = 1400;
const CAMERA_ALIGN_RATE = 3.2;
const CAMERA_TARGET_HEIGHT = 1.15;
/** Long frames are clamped for logic/smoothing; raw dt is kept for fps measurement. */
const MAX_LOGIC_DT = 0.1;
const MARKER_TURN_RATE = 12;
const MAX_SPEED_OVERRIDE = 200;
/** Default debug-marker speed preset: 2 = brisk (6 m/s). */
const DEFAULT_SPEED_LEVEL: SpeedLevel = 2;

function wrapAngle(angle: number): number {
  const twoPi = Math.PI * 2;
  let wrapped = (angle + Math.PI) % twoPi;
  if (wrapped < 0) wrapped += twoPi;
  return wrapped - Math.PI;
}

function clampPreset(index: number): number {
  if (!Number.isFinite(index)) return DEFAULT_PRESET_INDEX;
  return Math.min(ENVIRONMENT_PRESETS.length - 1, Math.max(0, Math.round(index)));
}

function round(value: number, decimals: number): number {
  if (!Number.isFinite(value)) return 0;
  const factor = 10 ** decimals;
  return Math.round(value * factor) / factor;
}

/**
 * Composition root for the world-streaming slice: loads world.json, streams the
 * start chunk, then runs the per-frame loop (streaming director update, debug
 * marker movement against the frontier, camera, HUD and debug snapshots).
 * No vehicle or traffic modules are instantiated here by design.
 */
export class App {
  private readonly options: AppOptions;

  private manifest!: WorldManifest;
  private startSlug = DEFAULT_START_SLUG;
  private scene!: SceneController;
  private environment!: Environment;
  private materials!: SharedMaterials;
  private store!: ChunkStore;
  private director!: StreamingDirector;
  private marker!: DebugMarker;
  private hud!: Hud;
  private input!: Input;

  private currentPreset = DEFAULT_PRESET_INDEX;
  private speedOverride: number | null = null;
  private movingSpeedMs = 0;
  private hudChunkSlug = '';

  private readonly frameDurations: number[] = [];
  private frameMs = 0;
  private fps = 0;
  private renderedFrames = 0;
  private lastDebugAt = 0;
  private lastHudAt = 0;

  constructor(options: AppOptions) {
    this.options = options;
  }

  async start(): Promise<void> {
    const params = new URLSearchParams(window.location.search);
    const requested = params.get('chunk');

    this.options.onProgress?.('Loading world manifest…');
    this.manifest = await loadWorldManifest('./maps/');
    const startSlug =
      requested && this.manifest.has(requested) ? requested : DEFAULT_START_SLUG;
    if (!this.manifest.has(startSlug)) {
      throw new Error(`Start chunk "${startSlug}" is not present in world.json`);
    }
    this.startSlug = startSlug;
    const startDef = this.manifest.requireChunk(startSlug);

    this.options.onProgress?.(`Loading ${startDef.name}…`);
    this.scene = new SceneController(this.options.canvas);
    this.environment = new Environment(this.scene.scene);
    this.materials = new SharedMaterials(this.scene.scene);
    this.store = new ChunkStore({
      manifest: this.manifest,
      scene: this.scene.scene,
      materials: this.materials,
    });

    // Startup fetches only the start chunk; chain successors are prefetched in
    // the background once the render loop is running.
    await this.store.loadNow(startSlug);
    const startRecord = this.store.record(startSlug);
    if (!startRecord.spawn) throw new Error(`Start chunk "${startSlug}" has no spawn point`);

    this.director = new StreamingDirector({
      scene: this.scene.scene,
      manifest: this.manifest,
      store: this.store,
      materials: this.materials,
      environment: this.environment,
    });

    const spawnWorld = localToWorld(startRecord.def, startRecord.spawn.x, startRecord.spawn.z);
    this.marker = new DebugMarker(this.scene.scene);
    this.marker.setPosition(spawnWorld.x, spawnWorld.z);
    this.marker.setHeading(startRecord.spawn.heading);
    this.marker.setSpeedLevel(DEFAULT_SPEED_LEVEL);
    this.marker.addShadowCasters(this.environment.shadowGenerator);
    this.marker.sync(0);

    this.director.start(startSlug, spawnWorld.x, spawnWorld.z);

    this.hud = new Hud(this.options.hudRoot, this.manifest);
    this.hud.setChunk(startDef);
    this.input = new Input(this.options.canvas);

    this.installDebugApi();
    this.setPreset(DEFAULT_PRESET_INDEX, true);
    this.updateHud();
    this.publishDebug();

    this.scene.start(
      (dt) => this.frame(dt),
      () => this.afterRender(),
    );
  }

  dispose(): void {
    this.scene?.stop();
    this.input?.dispose();
    this.hud?.dispose();
    this.director?.dispose();
    this.marker?.dispose();
    this.store?.dispose();
    this.materials?.dispose();
    this.scene?.dispose();
  }

  private get currentSpeedMs(): number {
    return this.speedOverride ?? this.marker.speed;
  }

  private installDebugApi(): void {
    window.__NCR_READY__ = false;
    window.__NCR_SET_PRESET__ = (index: number) => this.setPreset(index, false);
    window.__NCR_TELEPORT__ = (x: number, z: number) => this.teleportTo(x, z);
    window.__NCR_GOTO_CHUNK__ = (slug: string) => this.gotoChunk(slug);
    window.__NCR_SET_SPEED__ = (metersPerSecond: number) => this.setSpeedOverride(metersPerSecond);
  }

  /** Applies preset 0..3 (clamped) and pushes glow levels to the shared materials. */
  private setPreset(requested: number, snapCamera: boolean): number {
    const index = clampPreset(requested);
    const preset = this.environment.applyPreset(index);
    this.materials.setWindowGlow(preset.windowGlow);
    this.currentPreset = index;
    this.hud.setPresetName(preset.name);
    if (snapCamera) this.snapCameraBehind();
    return index;
  }

  private setSpeedLevel(level: SpeedLevel): void {
    this.speedOverride = null;
    this.marker.setSpeedLevel(level);
  }

  private setSpeedOverride(metersPerSecond: number): number {
    if (!Number.isFinite(metersPerSecond) || metersPerSecond < 0) {
      throw new Error('__NCR_SET_SPEED__ expects a finite, non-negative speed in m/s');
    }
    const clamped = Math.min(metersPerSecond, MAX_SPEED_OVERRIDE);
    this.speedOverride = clamped;
    this.marker.setSpeed(clamped);
    return clamped;
  }

  private teleportTo(x: number, z: number): void {
    if (!Number.isFinite(x) || !Number.isFinite(z)) {
      throw new Error('__NCR_TELEPORT__ expects finite world x, z');
    }
    this.marker.setPosition(x, z);
    this.movingSpeedMs = 0;
    this.scene.camera.target.set(x, CAMERA_TARGET_HEIGHT, z);
  }

  private async gotoChunk(slug: string): Promise<void> {
    const def = this.manifest.chunk(slug);
    if (!def) throw new Error(`Unknown chunk "${slug}"`);
    const record = this.store.record(slug);
    let spawn = record.spawn;
    if (!spawn) {
      // The chunk may not have been fetched yet; a one-off map read gives its spawn.
      const url = `${this.manifest.mapsBaseUrl}${def.map}`;
      const response = await fetch(url);
      if (!response.ok) {
        throw new Error(`Map request failed (${response.status} ${response.statusText}): ${url}`);
      }
      const data = (await response.json()) as {
        spawn?: { x?: unknown; z?: unknown; heading?: unknown };
      };
      const raw = data.spawn;
      if (
        !raw ||
        typeof raw.x !== 'number' ||
        typeof raw.z !== 'number' ||
        !Number.isFinite(raw.x) ||
        !Number.isFinite(raw.z)
      ) {
        throw new Error(`Chunk "${slug}" has no valid spawn in ${def.map}`);
      }
      spawn = {
        x: raw.x,
        z: raw.z,
        heading: typeof raw.heading === 'number' && Number.isFinite(raw.heading) ? raw.heading : 0,
      };
      record.spawn = spawn;
    }
    const world = localToWorld(def, spawn.x, spawn.z);
    this.marker.setHeading(spawn.heading);
    this.teleportTo(world.x, world.z);
    this.snapCameraBehind();
  }

  private async resetToSector18(): Promise<void> {
    try {
      await this.gotoChunk('sector18');
    } catch (error) {
      console.warn('[NCR] reset to sector18 failed:', error);
    }
  }

  private frame(rawDt: number): void {
    const now = performance.now();
    const dt = Number.isFinite(rawDt) && rawDt > 0 ? rawDt : 0;
    const logicDt = Math.min(dt, MAX_LOGIC_DT);

    if (this.input.justPressed('KeyT')) {
      this.setPreset((this.currentPreset + 1) % ENVIRONMENT_PRESETS.length, false);
    }
    if (this.input.justPressed('KeyR')) void this.resetToSector18();
    if (this.input.justPressed('Digit1')) this.setSpeedLevel(1);
    if (this.input.justPressed('Digit2')) this.setSpeedLevel(2);
    if (this.input.justPressed('Digit3')) this.setSpeedLevel(3);

    // 1. Streaming tick BEFORE marker movement so a chunk crossing swaps
    //    colliders/bounds/frontier and enables Ready meshes before we move.
    const activated = this.director.update(now, this.marker.x, this.marker.z, this.currentSpeedMs);

    // 2. Marker movement against the Ready-chunk frontier and owned colliders.
    this.moveMarker(logicDt);
    this.marker.sync(now);

    // 3. Environment/camera follow.
    this.environment.focusOn(this.marker.x, this.marker.z);
    this.updateCamera(logicDt);
    this.input.endFrame();

    // 4. Background fetch/build: at most one build per frame, never on an
    //    activation frame and never before the first frame has rendered.
    if (!activated && this.renderedFrames >= 1) {
      this.store.pump(now, this.frameMs);
    }

    // 5. Rolling frame metrics over real frame deltas.
    this.frameDurations.push(Math.min(dt * 1000, 2000));
    if (this.frameDurations.length > ROLLING_WINDOW) this.frameDurations.shift();
    let total = 0;
    for (const duration of this.frameDurations) total += duration;
    this.frameMs = total / this.frameDurations.length;
    this.fps = this.frameMs > 0 ? 1000 / this.frameMs : 0;

    // 6. Throttled HUD.
    if (now - this.lastHudAt >= HUD_INTERVAL_MS) {
      this.lastHudAt = now;
      this.updateHud();
    }
  }

  private moveMarker(dt: number): void {
    if (dt <= 0) {
      this.movingSpeedMs = 0;
      return;
    }
    const input = this.input;
    const forward =
      (input.isDown('KeyW', 'ArrowUp') ? 1 : 0) - (input.isDown('KeyS', 'ArrowDown') ? 1 : 0);
    const strafe =
      (input.isDown('KeyD', 'ArrowRight') ? 1 : 0) - (input.isDown('KeyA', 'ArrowLeft') ? 1 : 0);
    if (forward === 0 && strafe === 0) {
      this.movingSpeedMs = 0;
      return;
    }

    // Camera-relative movement on the ground plane.
    const alpha = this.scene.camera.alpha;
    const fx = -Math.cos(alpha);
    const fz = -Math.sin(alpha);
    const rx = -fz;
    const rz = fx;
    let dx = forward * fx + strafe * rx;
    let dz = forward * fz + strafe * rz;
    const length = Math.hypot(dx, dz);
    if (length < 1e-6) {
      this.movingSpeedMs = 0;
      return;
    }
    dx /= length;
    dz /= length;

    const boost = input.isDown('ShiftLeft', 'ShiftRight') ? SHIFT_MULTIPLIER : 1;
    const step = this.currentSpeedMs * boost * dt;
    const prevX = this.marker.x;
    const prevZ = this.marker.z;

    // Axis-separated slide: X first, then Z, each gated by the frontier.
    const nextX = prevX + dx * step;
    if (this.director.canStandAt(nextX, prevZ)) this.marker.x = nextX;
    const nextZ = prevZ + dz * step;
    if (this.director.canStandAt(this.marker.x, nextZ)) this.marker.z = nextZ;

    const movedX = this.marker.x - prevX;
    const movedZ = this.marker.z - prevZ;
    const moved = Math.hypot(movedX, movedZ);
    if (moved > 1e-4) {
      const targetHeading = Math.atan2(movedX, movedZ);
      const delta = wrapAngle(targetHeading - this.marker.heading);
      this.marker.setHeading(this.marker.heading + delta * (1 - Math.exp(-MARKER_TURN_RATE * dt)));
      this.movingSpeedMs = moved / dt;
    } else {
      this.movingSpeedMs = 0;
    }
  }

  private updateCamera(dt: number): void {
    const camera = this.scene.camera;
    camera.target.x = this.marker.x;
    camera.target.y = CAMERA_TARGET_HEIGHT;
    camera.target.z = this.marker.z;

    const userIsOrbiting = this.input.isDragging || this.input.msSinceDragEnd < DRAG_RESUME_MS;
    if (!userIsOrbiting && dt > 0) {
      // ArcRotateCamera sits at (cos a, sin a) * radius around the target in XZ;
      // behind the marker (opposite its forward vector) is alpha = -heading - PI/2.
      const desiredAlpha = -this.marker.heading - Math.PI / 2;
      const delta = wrapAngle(desiredAlpha - camera.alpha);
      camera.alpha += delta * (1 - Math.exp(-CAMERA_ALIGN_RATE * dt));
    }
  }

  private snapCameraBehind(): void {
    const camera = this.scene.camera;
    camera.alpha = -this.marker.heading - Math.PI / 2;
    camera.target.set(this.marker.x, CAMERA_TARGET_HEIGHT, this.marker.z);
  }

  private afterRender(): void {
    this.renderedFrames++;
    const now = performance.now();
    // Sleep/evict decisions run after the frame has been drawn.
    this.director.postRender(now, this.marker.x, this.marker.z);
    if (this.renderedFrames === 1) {
      this.lastDebugAt = now;
      this.publishDebug();
      window.__NCR_READY__ = true;
      this.options.onFirstFrame?.();
      return;
    }
    if (now - this.lastDebugAt >= DEBUG_INTERVAL_MS) {
      this.lastDebugAt = now;
      this.publishDebug();
    }
  }

  private updateHud(): void {
    const currentSlug = this.director.currentSlug;
    const currentDef = currentSlug ? this.manifest.chunk(currentSlug) ?? null : null;
    const key = currentDef?.slug ?? '';
    if (key !== this.hudChunkSlug) {
      this.hudChunkSlug = key;
      this.hud.setChunk(currentDef);
    }
    const activeSlugs = this.store
      .records()
      .filter((record) => record.state === 'Active')
      .map((record) => record.def.slug);
    this.hud.update({
      currentSlug,
      activeSlugs,
      chainSlugs: currentSlug ? [...this.manifest.chainNeighbors(currentSlug)] : [],
      x: this.marker.x,
      z: this.marker.z,
      heading: this.marker.heading,
      speedMs: this.movingSpeedMs,
      fps: this.fps,
      frameMs: this.frameMs,
      drawCalls: this.scene.drawCalls,
      residentCount: this.store.builtRecords().length,
    });
  }

  private publishDebug(): void {
    const currentSlug = this.director.currentSlug;
    const chunks: Record<string, WorldChunkDebug> = {};
    const activeChunks: string[] = [];
    const readyChunks: string[] = [];
    let activeBuildings = 0;
    let activeRoads = 0;

    for (const record of this.store.records()) {
      const state = record.state;
      const resident =
        record.fragment !== null && (state === 'Ready' || state === 'Active' || state === 'Sleeping');
      const active = state === 'Active';
      if (active) {
        activeChunks.push(record.def.slug);
        activeBuildings += record.keptBuildings;
        activeRoads += record.keptRoads;
      }
      if (resident) readyChunks.push(record.def.slug);
      chunks[record.def.slug] = {
        state,
        active,
        resident,
        fetchMs: round(record.fetchMs, 2),
        buildMs: round(record.buildMs, 2),
        activateMs: round(record.activateMs, 3),
        // activateMs is the enable + glow-swap time measured by the director.
        activatedAt: record.activatedAt > 0 ? record.activatedAt : null,
        keptBuildings: record.keptBuildings,
        droppedBuildings: record.droppedBuildings,
        keptRoads: record.keptRoads,
        droppedRoads: record.droppedRoads,
        keptParks: record.keptParks,
        droppedParks: record.droppedParks,
        attempts: record.attempts,
        error: record.error,
      };
    }

    const sortedFrames = [...this.frameDurations].sort((a, b) => a - b);
    const p95Index = Math.max(0, Math.min(sortedFrames.length - 1, Math.ceil(sortedFrames.length * 0.95) - 1));
    const frameMsP95 = sortedFrames.length > 0 ? sortedFrames[p95Index]! : 0;

    const world: NcrWorldDebug = {
      currentSlug,
      startSlug: this.startSlug,
      player: {
        x: round(this.marker.x, 2),
        z: round(this.marker.z, 2),
        speed: round(this.movingSpeedMs, 2),
        heading: round(this.marker.heading, 4),
      },
      chunks,
      activeChunks,
      readyChunks,
      residentCount: readyChunks.length,
      residentSlugs: readyChunks,
      drawCalls: this.scene.drawCalls,
      fps: round(this.fps, 1),
      frameMs: round(this.frameMs, 2),
      frameMsP95: round(frameMsP95, 2),
      preset: this.currentPreset,
      presetName: ENVIRONMENT_PRESETS[this.currentPreset]!.name,
      vehicles: 0,
      shadowChunks: this.director.shadowChunks,
      glowChunk: this.director.glowChunk,
    };
    window.__NCR_WORLD_DEBUG__ = world;

    const basic: NcrDebugSnapshot = {
      fps: round(this.fps, 1),
      frameMs: round(this.frameMs, 2),
      preset: this.currentPreset,
      presetName: ENVIRONMENT_PRESETS[this.currentPreset]!.name,
      speedKmh: round(this.movingSpeedMs * 3.6, 1),
      speedMs: round(this.movingSpeedMs, 2),
      x: round(this.marker.x, 2),
      z: round(this.marker.z, 2),
      buildings: activeBuildings,
      roads: activeRoads,
      traffic: 0,
      vehicles: 0,
      chunk: currentSlug,
      drawCalls: this.scene.drawCalls,
      activeChunks,
    };
    window.__NCR_DEBUG__ = basic;
  }
}
