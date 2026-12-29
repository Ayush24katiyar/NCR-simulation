import { describe, expect, it } from 'vitest';
import type { VehicleInput, VehicleState, VehicleWorld } from './vehicle';
import { createVehicleState, defaultVehicleConfig, stepVehicle } from './vehicle';

const DT = 1 / 60;
const OPEN_WORLD: VehicleWorld = {
  bounds: { minX: -100, maxX: 100, minZ: -100, maxZ: 100 },
  colliders: [],
};

function drive(
  start: VehicleState,
  input: VehicleInput,
  seconds: number,
  world: VehicleWorld = OPEN_WORLD,
): VehicleState {
  let state = start;
  const steps = Math.round(seconds / DT);
  for (let i = 0; i < steps; i++) {
    state = stepVehicle(state, input, DT, defaultVehicleConfig, world);
  }
  return state;
}

const COAST: VehicleInput = { throttle: 0, steer: 0, brake: false };
const FORWARD: VehicleInput = { throttle: 1, steer: 0, brake: false };
const REVERSE: VehicleInput = { throttle: -1, steer: 0, brake: false };
const BRAKE: VehicleInput = { throttle: 0, steer: 0, brake: true };

describe('stepVehicle', () => {
  it('accelerates forward along +Z at heading 0', () => {
    const after = drive(createVehicleState(0, 0, 0), FORWARD, 1);
    expect(after.speed).toBeGreaterThan(7);
    expect(after.speed).toBeLessThanOrEqual(defaultVehicleConfig.maxSpeed);
    expect(after.z).toBeGreaterThan(3);
    expect(after.x).toBe(0);
    expect(after.heading).toBe(0);
  });

  it('caps speed at maxSpeed', () => {
    const after = drive(createVehicleState(0, 0, 0), FORWARD, 10);
    expect(after.speed).toBe(defaultVehicleConfig.maxSpeed);
  });

  it('coasts to a stop with drag', () => {
    const moving = drive(createVehicleState(0, 0, 0), FORWARD, 1);
    const stopped = drive(moving, COAST, 10);
    expect(stopped.speed).toBe(0);
  });

  it('brakes to a stop without reversing', () => {
    const moving = drive(createVehicleState(0, 0, 0), FORWARD, 2);
    const braked = drive(moving, BRAKE, 3);
    expect(braked.speed).toBe(0);
    expect(moving.speed).toBeGreaterThan(10);
  });

  it('reverses along -Z with negative throttle and caps at maxReverse', () => {
    const after = drive(createVehicleState(0, 0, 0), REVERSE, 4);
    expect(after.speed).toBe(defaultVehicleConfig.maxReverse);
    expect(after.z).toBeLessThan(-5);
    expect(after.x).toBe(0);
  });

  it('only steers while moving, and forward steering turns toward +X', () => {
    const parked = drive(createVehicleState(0, 0, 0), { throttle: 0, steer: 1, brake: false }, 1);
    expect(parked.heading).toBe(0);

    const moving = drive(createVehicleState(0, 0, 0), { throttle: 1, steer: 1, brake: false }, 1.5);
    expect(moving.heading).toBeGreaterThan(0.3);
    expect(moving.x).toBeGreaterThan(0.5);
    expect(moving.steer).toBe(1);
  });

  it('reverses the steering direction when backing up', () => {
    const reversing = drive(
      createVehicleState(0, 0, 0),
      { throttle: -1, steer: 1, brake: false },
      1.5,
    );
    expect(reversing.speed).toBeLessThan(0);
    expect(reversing.heading).toBeLessThan(-0.2);
  });

  it('clamps the integration step to 0.05 s', () => {
    const start = createVehicleState(0, 0, 0);
    const withLongStep = stepVehicle(start, FORWARD, 10, defaultVehicleConfig, OPEN_WORLD);
    const withClampedStep = stepVehicle(start, FORWARD, 0.05, defaultVehicleConfig, OPEN_WORLD);
    expect(withLongStep).toEqual(withClampedStep);
  });

  it('is deterministic for identical input sequences', () => {
    const inputs: VehicleInput[] = [
      { throttle: 1, steer: 0.3, brake: false },
      { throttle: 0.5, steer: -0.8, brake: false },
      { throttle: 0, steer: 0, brake: true },
      { throttle: -1, steer: 0.6, brake: false },
    ];
    const runOnce = () => {
      let state = createVehicleState(1, 2, 0.4);
      for (let i = 0; i < 240; i++) {
        state = stepVehicle(state, inputs[i % inputs.length]!, DT, defaultVehicleConfig, OPEN_WORLD);
      }
      return state;
    };
    expect(runOnce()).toEqual(runOnce());
  });

  it('is blocked by a building AABB and bleeds off speed', () => {
    const world: VehicleWorld = {
      bounds: { minX: -50, maxX: 50, minZ: -50, maxZ: 50 },
      // Building face starts at z = 5; the car radius is 1.1, so the car centre stops at z <= 3.9.
      colliders: [[-6, 5, 6, 10]],
    };
    const after = drive(createVehicleState(0, 0, 0), FORWARD, 5, world);
    expect(after.z).toBeLessThanOrEqual(5 - defaultVehicleConfig.collisionRadius);
    expect(after.z).toBeGreaterThan(3.8);
    expect(Math.abs(after.speed)).toBeLessThan(0.1);
  });

  it('slides along a wall on the free axis and rounds the corner', () => {
    const world: VehicleWorld = {
      bounds: { minX: -50, maxX: 50, minZ: -50, maxZ: 50 },
      colliders: [[-0.5, 2, 4, 8]],
    };
    // Heading 45 deg drives diagonally into the building's south-west face.
    const hitting = drive(
      createVehicleState(-2.5, -4, Math.PI / 4),
      { throttle: 1, steer: 0, brake: false },
      2.2,
      world,
    );
    // While pressed against the face, Z is pinned below (2 - 1.1) and the car keeps sliding in X.
    const faceZ = 2 - defaultVehicleConfig.collisionRadius;
    if (hitting.x < 4 + defaultVehicleConfig.collisionRadius) {
      expect(hitting.z).toBeLessThanOrEqual(faceZ + 1e-9);
    }
    expect(hitting.x).toBeGreaterThan(-0.5);
    expect(hitting.speed).toBeGreaterThan(1);

    const past = drive(hitting, { throttle: 1, steer: 0, brake: false }, 1.5, world);
    expect(past.x).toBeGreaterThan(4 + defaultVehicleConfig.collisionRadius);
    expect(past.z).toBeGreaterThan(2);
  });

  it('never tunnels through a thin collider at high speed', () => {
    const world: VehicleWorld = {
      bounds: { minX: -50, maxX: 50, minZ: -50, maxZ: 50 },
      colliders: [[-10, 20, 10, 20.2]],
    };
    const after = drive(createVehicleState(0, 0, 0), FORWARD, 6, world);
    expect(after.z).toBeLessThanOrEqual(20 - defaultVehicleConfig.collisionRadius);
  });

  it('clamps the car to the world bounds', () => {
    const world: VehicleWorld = {
      bounds: { minX: -5, maxX: 5, minZ: -5, maxZ: 5 },
      colliders: [],
    };
    const forward = drive(createVehicleState(0, 0, 0), FORWARD, 3, world);
    expect(forward.z).toBe(5);
    expect(forward.x).toBe(0);

    const backward = drive(createVehicleState(0, 0, 0), REVERSE, 3, world);
    expect(backward.z).toBe(-5);
  });
});
