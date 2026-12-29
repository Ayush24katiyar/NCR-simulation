import type { ColliderBox, MapBounds } from '@ncr/shared';

/**
 * Pure arcade car simulation. No engine, DOM, Node or randomness: callers pass
 * fixed time steps and the world description, and always get a new state back.
 */

export interface VehicleState {
  x: number;
  z: number;
  /** Radians. 0 faces +Z; forward = (sin heading, cos heading). */
  heading: number;
  /** Signed speed along the forward axis, m/s. Negative is reverse. */
  speed: number;
  /** Last applied steering input, -1..1. */
  steer: number;
}

export interface VehicleInput {
  /** -1 (reverse) .. 1 (accelerate). */
  throttle: number;
  /** -1 (left) .. 1 (right, heading increases). */
  steer: number;
  brake: boolean;
}

export interface VehicleConfig {
  maxSpeed: number;
  maxReverse: number;
  accel: number;
  brakeDecel: number;
  /** Rolling drag / engine braking when coasting, m/s^2. */
  drag: number;
  maxTurnRate: number;
  collisionRadius: number;
}

export interface VehicleWorld {
  bounds: MapBounds;
  colliders: readonly ColliderBox[];
}

export const defaultVehicleConfig: VehicleConfig = {
  maxSpeed: 18,
  maxReverse: -6,
  accel: 9,
  brakeDecel: 22,
  drag: 2.2,
  maxTurnRate: 1.9,
  collisionRadius: 1.1,
};

/** Fixed steps longer than this are clamped, so a stalled tab cannot tunnel a car through a wall. */
const MAX_DT = 0.05;
/** Steering reaches full authority at this speed; below it the turn rate scales with speed. */
const FULL_STEER_SPEED = 6;
/** Speed kept after a head-on collision that neither axis could slide around. */
const BLOCKED_SPEED_FACTOR = 0.25;

function clamp(value: number, min: number, max: number): number {
  return value < min ? min : value > max ? max : value;
}

function moveToward(value: number, target: number, maxDelta: number): number {
  if (value < target) return Math.min(target, value + maxDelta);
  if (value > target) return Math.max(target, value - maxDelta);
  return value;
}

function wrapAngle(angle: number): number {
  const twoPi = Math.PI * 2;
  let wrapped = angle % twoPi;
  if (wrapped > Math.PI) wrapped -= twoPi;
  else if (wrapped <= -Math.PI) wrapped += twoPi;
  return wrapped;
}

function isBlocked(
  x: number,
  z: number,
  radius: number,
  colliders: readonly ColliderBox[],
): boolean {
  for (const [minX, minZ, maxX, maxZ] of colliders) {
    if (x > minX - radius && x < maxX + radius && z > minZ - radius && z < maxZ + radius) {
      return true;
    }
  }
  return false;
}

export function createVehicleState(x: number, z: number, heading = 0): VehicleState {
  return { x, z, heading, speed: 0, steer: 0 };
}

export function stepVehicle(
  state: VehicleState,
  input: VehicleInput,
  dt: number,
  config: VehicleConfig,
  world: VehicleWorld,
): VehicleState {
  const step = clamp(Number.isFinite(dt) ? dt : 0, 0, MAX_DT);
  const throttle = clamp(Number.isFinite(input.throttle) ? input.throttle : 0, -1, 1);
  const steerInput = clamp(Number.isFinite(input.steer) ? input.steer : 0, -1, 1);

  let speed = state.speed;
  if (input.brake) {
    speed = moveToward(speed, 0, config.brakeDecel * step);
  } else if (throttle > 0) {
    // Pressing forward while reversing brakes first, then accelerates.
    if (speed < 0) speed = Math.min(0, speed + config.brakeDecel * throttle * step);
    else speed = Math.min(config.maxSpeed, speed + config.accel * throttle * step);
  } else if (throttle < 0) {
    // Pressing reverse while moving forward brakes first, then backs up.
    const reverseAmount = -throttle;
    if (speed > 0) speed = Math.max(0, speed - config.brakeDecel * reverseAmount * step);
    else speed = Math.max(config.maxReverse, speed - config.accel * reverseAmount * step);
  } else {
    speed = moveToward(speed, 0, config.drag * step);
  }
  speed = clamp(speed, config.maxReverse, config.maxSpeed);

  const absSpeed = Math.abs(speed);
  const steerAuthority = absSpeed > 0 ? Math.min(1, absSpeed / FULL_STEER_SPEED) : 0;
  const direction = speed >= 0 ? 1 : -1;
  const heading = wrapAngle(
    state.heading + steerInput * config.maxTurnRate * steerAuthority * direction * step,
  );

  const prevX = state.x;
  const prevZ = state.z;
  let x = prevX + Math.sin(heading) * speed * step;
  let z = prevZ + Math.cos(heading) * speed * step;

  const radius = config.collisionRadius;
  if (isBlocked(x, z, radius, world.colliders)) {
    // A slide only counts when that axis actually moved; otherwise it is a head-on hit.
    if (x !== prevX && !isBlocked(x, prevZ, radius, world.colliders)) {
      // Slide along X with Z pinned.
      z = prevZ;
    } else if (z !== prevZ && !isBlocked(prevX, z, radius, world.colliders)) {
      // Slide along Z with X pinned.
      x = prevX;
    } else {
      // Fully blocked: stay put and bleed off speed.
      x = prevX;
      z = prevZ;
      speed *= BLOCKED_SPEED_FACTOR;
      if (Math.abs(speed) < 0.05) speed = 0;
    }
  }

  x = clamp(x, world.bounds.minX, world.bounds.maxX);
  z = clamp(z, world.bounds.minZ, world.bounds.maxZ);

  return { x, z, heading, speed, steer: steerInput };
}
