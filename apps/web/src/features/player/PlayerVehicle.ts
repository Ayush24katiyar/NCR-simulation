import type { ShadowGenerator } from '@babylonjs/core/Lights/Shadows/shadowGenerator';
import type { Scene } from '@babylonjs/core/scene';
import {
  createVehicleState,
  defaultVehicleConfig,
  stepVehicle,
} from '@ncr/sim';
import type { VehicleInput, VehicleState, VehicleWorld } from '@ncr/sim';
import type { MapData, SpawnPoint } from '@ncr/shared';
import type { Input } from '../../platform/input';
import { AutoRickshaw } from './AutoRickshaw';

/** Fixed simulation step; matches the 60 Hz baseline in the architecture doc. */
export const PLAYER_STEP_SECONDS = 1 / 60;
/** Upper bound on catch-up steps per rendered frame so slow frames do not spiral. */
export const MAX_PLAYER_STEPS_PER_FRAME = 5;
/** Frame deltas above this are treated as a stall; the sim simply skips the gap. */
const MAX_FRAME_SECONDS = 0.1;

/**
 * Owns the player's VehicleState from @ncr/sim plus its input mapping and the
 * procedural AutoRickshaw visual. App feeds it bus-level input and the frame delta.
 */
export class PlayerVehicle {
  private state: VehicleState;
  private readonly config = defaultVehicleConfig;
  private readonly world: VehicleWorld;
  private readonly spawn: SpawnPoint;
  private readonly visual: AutoRickshaw;
  private accumulator = 0;

  constructor(scene: Scene, map: MapData) {
    this.spawn = map.spawn;
    this.world = {
      bounds: map.bounds,
      colliders: map.buildings.map((building) => building.collider),
    };
    this.state = createVehicleState(map.spawn.x, map.spawn.z, map.spawn.heading);
    this.visual = new AutoRickshaw(scene);
    this.syncVisual();
  }

  get current(): Readonly<VehicleState> {
    return this.state;
  }

  get x(): number {
    return this.state.x;
  }

  get z(): number {
    return this.state.z;
  }

  get heading(): number {
    return this.state.heading;
  }

  get speedKmh(): number {
    return Math.abs(this.state.speed) * 3.6;
  }

  update(dtSeconds: number, input: Input): void {
    if (input.justPressed('KeyR')) this.reset();

    const controls: VehicleInput = {
      throttle: (input.isDown('KeyW', 'ArrowUp') ? 1 : 0) - (input.isDown('KeyS', 'ArrowDown') ? 1 : 0),
      steer: (input.isDown('KeyD', 'ArrowRight') ? 1 : 0) - (input.isDown('KeyA', 'ArrowLeft') ? 1 : 0),
      brake: input.isDown('Space'),
    };

    const frameDt = Math.min(Math.max(Number.isFinite(dtSeconds) ? dtSeconds : 0, 0), MAX_FRAME_SECONDS);
    this.accumulator = Math.min(
      this.accumulator + frameDt,
      PLAYER_STEP_SECONDS * MAX_PLAYER_STEPS_PER_FRAME,
    );

    let steps = 0;
    while (this.accumulator >= PLAYER_STEP_SECONDS && steps < MAX_PLAYER_STEPS_PER_FRAME) {
      this.state = stepVehicle(
        this.state,
        controls,
        PLAYER_STEP_SECONDS,
        this.config,
        this.world,
      );
      this.accumulator -= PLAYER_STEP_SECONDS;
      steps++;
    }
    // A full catch-up means the frame was slower than the sim allows; drop the backlog.
    if (steps === MAX_PLAYER_STEPS_PER_FRAME) this.accumulator = 0;

    this.syncVisual();
    this.visual.setMotion(
      this.state.speed,
      this.state.steer,
      steps * PLAYER_STEP_SECONDS,
      frameDt,
    );
  }

  reset(): void {
    this.state = createVehicleState(this.spawn.x, this.spawn.z, this.spawn.heading);
    this.accumulator = 0;
    this.visual.resetMotion();
    this.syncVisual();
  }

  setLightLevel(level: number): void {
    this.visual.setLightLevel(level);
  }

  addShadowCasters(generator: ShadowGenerator): void {
    this.visual.addShadowCasters(generator);
  }

  dispose(): void {
    this.visual.dispose();
  }

  private syncVisual(): void {
    this.visual.setTransform(this.state.x, this.state.z, this.state.heading);
  }
}
