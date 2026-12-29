import type { MapData } from '@ncr/shared';
import { Hud } from '../features/hud';
import { PlayerVehicle } from '../features/player';
import { TrafficSystem } from '../features/traffic';
import { Input } from '../platform/input';
import type { NcrDebugSnapshot } from '../types';
import {
  DEFAULT_PRESET_INDEX,
  ENVIRONMENT_PRESETS,
  Environment,
} from '../world/Environment';
import { MapMesh } from '../world/MapMesh';
import { SceneController } from '../world/SceneController';
import { EventBus } from './EventBus';
import type { AppEvents } from './EventBus';

export interface AppOptions {
  canvas: HTMLCanvasElement;
  hudRoot: HTMLElement;
  /** Called once after the first frame has been rendered and __NCR_READY__ is set. */
  onFirstFrame?: () => void;
}

const MAP_URL = './maps/sector18.json';
const ROLLING_WINDOW = 60;
const DEBUG_INTERVAL_MS = 500;
const HUD_INTERVAL_MS = 100;
/** How long the camera stays user-controlled after the last orbit drag. */
const DRAG_RESUME_MS = 1400;
const CAMERA_ALIGN_RATE = 3.2;
const CAMERA_TARGET_HEIGHT = 1.15;
/** Long frames are clamped for logic/smoothing; raw dt is kept for fps measurement. */
const MAX_LOGIC_DT = 0.1;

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

async function loadMap(): Promise<MapData> {
  const response = await fetch(MAP_URL);
  if (!response.ok) {
    throw new Error(`Map request failed (${response.status} ${response.statusText}): ${MAP_URL}`);
  }
  const data = (await response.json()) as Partial<MapData>;
  if (
    !data ||
    !data.bounds ||
    !data.spawn ||
    !Array.isArray(data.buildings) ||
    !Array.isArray(data.roads) ||
    !Array.isArray(data.pois) ||
    !Array.isArray(data.routes) ||
    !Array.isArray(data.parks)
  ) {
    throw new Error(`Map data at ${MAP_URL} is missing required fields`);
  }
  return data as MapData;
}

/**
 * Composition root for the slice: loads the map, builds world + features, then
 * runs the per-frame orchestration (input, sim, camera, HUD, debug hooks).
 */
export class App {
  private readonly options: AppOptions;
  private readonly bus = new EventBus<AppEvents>();

  private map!: MapData;
  private scene!: SceneController;
  private environment!: Environment;
  private mapMesh!: MapMesh;
  private player!: PlayerVehicle;
  private traffic!: TrafficSystem;
  private hud!: Hud;
  private input!: Input;

  private currentPreset = DEFAULT_PRESET_INDEX;
  private readonly frameDurations: number[] = [];
  private frameMs = 0;
  private fps = 0;
  private frameCount = 0;
  private lastDebugAt = 0;
  private lastHudAt = 0;

  constructor(options: AppOptions) {
    this.options = options;
  }

  async start(): Promise<void> {
    this.map = await loadMap();

    this.scene = new SceneController(this.options.canvas);
    this.environment = new Environment(this.scene.scene);
    this.mapMesh = new MapMesh(this.scene.scene, this.map);
    this.mapMesh.addShadowCasters(this.environment.shadowGenerator);

    this.player = new PlayerVehicle(this.scene.scene, this.map);
    this.player.addShadowCasters(this.environment.shadowGenerator);
    this.traffic = new TrafficSystem(this.scene.scene, this.map);
    this.traffic.addShadowCasters(this.environment.shadowGenerator);

    this.hud = new Hud(this.options.hudRoot, this.map);
    this.input = new Input(this.options.canvas);
    this.bus.on('presetChanged', ({ name }) => this.hud.setPresetName(name));

    this.setPreset(DEFAULT_PRESET_INDEX, true);
    this.scene.camera.target.set(this.player.x, CAMERA_TARGET_HEIGHT, this.player.z);

    window.__NCR_READY__ = false;
    window.__NCR_SET_PRESET__ = (index: number) => this.setPreset(index, false);
    this.scene.start((dt) => this.frame(dt));
  }

  dispose(): void {
    this.scene?.stop();
    this.input?.dispose();
    this.hud?.dispose();
    this.bus.clear();
    this.mapMesh?.dispose();
    this.player?.dispose();
    this.traffic?.dispose();
    this.scene?.dispose();
  }

  /** Applies preset 0..3 (clamped) and pushes glow levels to the world and vehicles. */
  private setPreset(requested: number, snapCamera: boolean): number {
    const index = clampPreset(requested);
    const preset = this.environment.applyPreset(index);
    this.mapMesh.setWindowGlow(preset.windowGlow);
    this.player.setLightLevel(preset.vehicleLightGlow);
    this.traffic.setLightLevel(preset.vehicleLightGlow);
    this.currentPreset = index;
    this.bus.emit('presetChanged', { index, name: preset.name });
    if (snapCamera) this.snapCameraBehind();
    return index;
  }

  private frame(rawDt: number): void {
    const now = performance.now();
    const dt = Number.isFinite(rawDt) && rawDt > 0 ? rawDt : 0;
    const logicDt = Math.min(dt, MAX_LOGIC_DT);

    const resetRequested = this.input.justPressed('KeyR');
    if (this.input.justPressed('KeyT')) {
      this.setPreset((this.currentPreset + 1) % ENVIRONMENT_PRESETS.length, false);
    }

    this.player.update(dt, this.input);
    this.traffic.update(logicDt);
    this.environment.focusOn(this.player.x, this.player.z);
    this.updateCamera(logicDt);
    if (resetRequested) this.snapCameraBehind();
    this.input.endFrame();

    // Rolling frame time over the latest frames, measured from real frame deltas.
    this.frameDurations.push(Math.min(dt * 1000, 2000));
    if (this.frameDurations.length > ROLLING_WINDOW) this.frameDurations.shift();
    let total = 0;
    for (const duration of this.frameDurations) total += duration;
    this.frameMs = total / this.frameDurations.length;
    this.fps = this.frameMs > 0 ? 1000 / this.frameMs : 0;

    if (now - this.lastHudAt >= HUD_INTERVAL_MS) {
      this.lastHudAt = now;
      this.hud.update({
        speedKmh: this.player.speedKmh,
        fps: this.fps,
        frameMs: this.frameMs,
        x: this.player.x,
        z: this.player.z,
        heading: this.player.heading,
        traffic: this.traffic.positions,
      });
    }

    if (now - this.lastDebugAt >= DEBUG_INTERVAL_MS) {
      this.lastDebugAt = now;
      this.publishDebug();
    }

    this.frameCount++;
    if (this.frameCount === 2) {
      // The first scene.render() has completed; later frames only keep it going.
      window.__NCR_READY__ = true;
      this.options.onFirstFrame?.();
    }
  }

  private updateCamera(dt: number): void {
    const camera = this.scene.camera;
    const state = this.player.current;
    camera.target.x = state.x;
    camera.target.y = CAMERA_TARGET_HEIGHT;
    camera.target.z = state.z;

    const userIsOrbiting = this.input.isDragging || this.input.msSinceDragEnd < DRAG_RESUME_MS;
    if (!userIsOrbiting && dt > 0) {
      // ArcRotateCamera sits at (cos a, sin a) * radius around the target in XZ;
      // behind the car (opposite its forward vector) is alpha = -heading - PI/2.
      const desiredAlpha = -state.heading - Math.PI / 2;
      const delta = wrapAngle(desiredAlpha - camera.alpha);
      camera.alpha += delta * (1 - Math.exp(-CAMERA_ALIGN_RATE * dt));
    }
  }

  private snapCameraBehind(): void {
    const camera = this.scene.camera;
    camera.alpha = -this.player.heading - Math.PI / 2;
    camera.target.set(this.player.x, CAMERA_TARGET_HEIGHT, this.player.z);
  }

  private publishDebug(): void {
    const debug: NcrDebugSnapshot = {
      fps: round(this.fps, 1),
      frameMs: round(this.frameMs, 2),
      preset: this.currentPreset,
      presetName: ENVIRONMENT_PRESETS[this.currentPreset]!.name,
      speedKmh: round(this.player.speedKmh, 1),
      x: round(this.player.x, 2),
      z: round(this.player.z, 2),
      buildings: this.mapMesh.stats.buildings,
      roads: this.mapMesh.stats.roads,
      traffic: this.traffic.count,
      drawCalls: this.scene.drawCalls,
    };
    window.__NCR_DEBUG__ = debug;
  }
}
