import { ArcRotateCamera } from '@babylonjs/core/Cameras/arcRotateCamera';
import { Engine } from '@babylonjs/core/Engines/engine';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { Scene } from '@babylonjs/core/scene';

export type FrameHook = (dtSeconds: number, elapsedSeconds: number) => void;

export const MIN_CAMERA_RADIUS = 14;
export const MAX_CAMERA_RADIUS = 80;
export const DEFAULT_CAMERA_RADIUS = 26;

/** Narrow view of Babylon's internal per-frame draw-call counter. */
interface DrawCallCounter {
  current: number;
  fetchNewFrame?: () => void;
}

/**
 * Owns the Babylon engine, scene and orbit camera plus the render loop. App owns
 * what happens each frame through the before/after hooks; the before hook runs
 * just before scene.render() and the optional after hook right after it.
 */
export class SceneController {
  readonly engine: Engine;
  readonly scene: Scene;
  readonly camera: ArcRotateCamera;

  private frameHook: FrameHook | null = null;
  private afterFrameHook: (() => void) | null = null;
  private lastTime = 0;
  private elapsed = 0;
  private started = false;
  private readonly drawCallCounter: DrawCallCounter | undefined;

  constructor(canvas: HTMLCanvasElement) {
    // DPR is pinned to 1 for the baseline scene; quality tiers can raise it later.
    this.engine = new Engine(
      canvas,
      true,
      { preserveDrawingBuffer: true, stencil: true, powerPreference: 'high-performance' },
      false,
    );
    this.scene = new Scene(this.engine);
    this.drawCallCounter = (this.engine as unknown as { _drawCalls?: DrawCallCounter })._drawCalls;

    this.camera = new ArcRotateCamera(
      'orbit-camera',
      -Math.PI / 2,
      1.06,
      DEFAULT_CAMERA_RADIUS,
      new Vector3(0, 1.15, 0),
      this.scene,
    );
    this.camera.fov = 0.9;
    this.camera.minZ = 0.5;
    // Covers the 900 m enable radius plus the largest orbit radius.
    this.camera.maxZ = 1400;
    this.camera.lowerRadiusLimit = MIN_CAMERA_RADIUS;
    this.camera.upperRadiusLimit = MAX_CAMERA_RADIUS;
    this.camera.lowerBetaLimit = 0.22;
    this.camera.upperBetaLimit = 1.46;
    this.camera.wheelDeltaPercentage = 0.025;
    this.camera.inertia = 0.78;
    // Gentle orbit so a short drag turns the view without flinging the camera around.
    this.camera.angularSensibilityX = 2200;
    this.camera.angularSensibilityY = 2200;
    // Panning is disabled so the debug marker stays the orbit target.
    this.camera.panningSensibility = 0;
    this.camera.attachControl(canvas, true);
    // Arrow keys move the marker; only pointer orbit and wheel zoom stay on the camera.
    this.camera.inputs.removeByType('ArcRotateCameraKeyboardMoveInput');

    window.addEventListener('resize', this.resize);
  }

  start(hook: FrameHook, afterHook?: () => void): void {
    if (this.started) return;
    this.started = true;
    this.frameHook = hook;
    this.afterFrameHook = afterHook ?? null;
    this.lastTime = performance.now();
    this.engine.runRenderLoop(() => {
      const now = performance.now();
      const dt = Math.max(0, (now - this.lastTime) / 1000);
      this.lastTime = now;
      this.elapsed += dt;
      // Hook first so it can read the previous frame's draw count, then reset the
      // counter (Babylon never resets it on its own) before rendering this frame.
      this.frameHook?.(dt, this.elapsed);
      this.drawCallCounter?.fetchNewFrame?.();
      this.scene.render();
      this.afterFrameHook?.();
    });
  }

  stop(): void {
    this.started = false;
    this.engine.stopRenderLoop();
  }

  /** Draw calls issued by the previous rendered frame, or 0 if not exposed. */
  get drawCalls(): number {
    return Math.max(0, Math.round(this.drawCallCounter?.current ?? 0));
  }

  get fps(): number {
    return this.engine.getFps();
  }

  readonly resize = (): void => {
    this.engine.resize();
  };

  dispose(): void {
    this.stop();
    window.removeEventListener('resize', this.resize);
    this.camera.detachControl();
    this.scene.dispose();
    this.engine.dispose();
  }
}
