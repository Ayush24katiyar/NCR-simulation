import { describe, expect, it } from 'vitest';
import type { TrafficCar, TrafficRoute } from './traffic';
import { createTraffic, routeLength, sampleRoute, stepTraffic } from './traffic';

/** 100 m x 100 m square loop, counter-clockwise in world XZ. */
const SQUARE: TrafficRoute = {
  points: [
    [0, 0],
    [100, 0],
    [100, 100],
    [0, 100],
  ],
};

/** Straight 300 m back-and-forth loop. */
const STRIP: TrafficRoute = {
  points: [
    [0, 0],
    [300, 0],
  ],
};

const ROUTES: TrafficRoute[] = [SQUARE, STRIP];
const LENGTHS = [400, 600];

describe('traffic', () => {
  it('measures closed loops, including the implicit closing segment', () => {
    expect(routeLength(SQUARE)).toBeCloseTo(400, 6);
    expect(routeLength(STRIP)).toBeCloseTo(600, 6);
    expect(routeLength(undefined)).toBe(0);
    expect(routeLength({ points: [] })).toBe(0);
  });

  it('creates deterministic cars spread along each route', () => {
    const cars = createTraffic(2, 4, LENGTHS, 7.5);
    expect(cars).toHaveLength(8);
    expect(cars.map((c) => c.id)).toEqual([0, 1, 2, 3, 4, 5, 6, 7]);
    for (const car of cars) {
      expect(car.distance).toBeGreaterThanOrEqual(0);
      expect(car.distance).toBeLessThan(LENGTHS[car.routeIndex]!);
      expect(car.speed).toBeGreaterThan(7.5 * 0.84);
      expect(car.speed).toBeLessThan(7.5 * 1.16);
    }
    expect(cars.filter((c) => c.routeIndex === 0)).toHaveLength(4);
    expect(cars.filter((c) => c.routeIndex === 1)).toHaveLength(4);
    expect(createTraffic(2, 4, LENGTHS, 7.5)).toEqual(cars);
  });

  it('skips routes with no length and tolerates zero counts', () => {
    expect(createTraffic(3, 2, [100, 0, 200], 8).map((c) => c.routeIndex)).toEqual([0, 0, 2, 2]);
    expect(createTraffic(0, 4, LENGTHS, 8)).toEqual([]);
    expect(createTraffic(2, 0, LENGTHS, 8)).toEqual([]);
  });

  it('advances cars by speed * dt and loops around the route', () => {
    const car: TrafficCar = { id: 0, routeIndex: 0, distance: 395, speed: 10 };
    let cars = [car];
    cars = stepTraffic(cars, ROUTES, 0.5);
    expect(cars[0]!.distance).toBeCloseTo(400 % 400, 9);
    cars = stepTraffic(cars, ROUTES, 0.25);
    expect(cars[0]!.distance).toBeCloseTo(2.5, 9);

    let wrapped: TrafficCar = { id: 1, routeIndex: 0, distance: 0, speed: 9 };
    for (let i = 0; i < 1000; i++) {
      wrapped = stepTraffic([wrapped], ROUTES, 1 / 60)[0]!;
      expect(Number.isFinite(wrapped.distance)).toBe(true);
      expect(wrapped.distance).toBeGreaterThanOrEqual(0);
      expect(wrapped.distance).toBeLessThan(400);
    }
    // 9 m/s for 1000/60 s is 150 m; the clock is deterministic, so check exact arc length.
    expect(wrapped.distance).toBeCloseTo((9 * 1000) / 60, 6);
  });

  it('does not mutate the input cars', () => {
    const cars = createTraffic(2, 4, LENGTHS, 7.5);
    const snapshot = structuredClone(cars);
    const next = stepTraffic(cars, ROUTES, 0.1);
    expect(cars).toEqual(snapshot);
    expect(next).not.toBe(cars);
    expect(next[0]).not.toBe(cars[0]);
  });

  it('samples positions along each segment with a finite heading', () => {
    const at = (distance: number, routeIndex = 0) =>
      sampleRoute(ROUTES, { id: 0, routeIndex, distance, speed: 8 });

    const east = at(50);
    expect(east.x).toBeCloseTo(50, 6);
    expect(east.z).toBeCloseTo(0, 6);
    // Heading follows forward = (sin h, cos h); moving +X is heading +PI/2.
    expect(east.heading).toBeCloseTo(Math.PI / 2, 6);

    const north = at(150);
    expect(north.x).toBeCloseTo(100, 6);
    expect(north.z).toBeCloseTo(50, 6);
    // Moving +Z is heading 0.
    expect(north.heading).toBeCloseTo(0, 6);

    const west = at(250);
    expect(west.x).toBeCloseTo(50, 6);
    expect(west.z).toBeCloseTo(100, 6);
    expect(west.heading).toBeCloseTo(-Math.PI / 2, 6);

    const south = at(350);
    expect(south.x).toBeCloseTo(0, 6);
    expect(south.z).toBeCloseTo(50, 6);
    expect(south.heading).toBeCloseTo(Math.PI, 6);

    const wrap = at(410);
    expect(wrap.x).toBeCloseTo(10, 6);
    expect(wrap.z).toBeCloseTo(0, 6);

    // The straight strip's loop runs back along the same line.
    const outbound = at(100, 1);
    expect(outbound.x).toBeCloseTo(100, 6);
    expect(outbound.z).toBeCloseTo(0, 6);
    const inbound = at(450, 1);
    expect(inbound.x).toBeCloseTo(150, 6);
    expect(inbound.z).toBeCloseTo(0, 6);
    expect(inbound.heading).toBeCloseTo(-Math.PI / 2, 6);
  });

  it('keeps every car on finite coordinates while driving for a minute', () => {
    let cars = createTraffic(ROUTES.length, 4, LENGTHS, 7.5);
    for (let i = 0; i < 3600; i++) {
      cars = stepTraffic(cars, ROUTES, 1 / 60);
    }
    for (const car of cars) {
      const sample = sampleRoute(ROUTES, car);
      expect(Number.isFinite(sample.x)).toBe(true);
      expect(Number.isFinite(sample.z)).toBe(true);
      expect(Number.isFinite(sample.heading)).toBe(true);
      expect(sample.x).toBeGreaterThanOrEqual(-1e-6);
      expect(sample.x).toBeLessThanOrEqual(300 + 1e-6);
      expect(sample.z).toBeGreaterThanOrEqual(-1e-6);
      expect(sample.z).toBeLessThanOrEqual(100 + 1e-6);
      if (car.routeIndex === 0) {
        expect(sample.x).toBeLessThanOrEqual(100 + 1e-6);
      } else {
        expect(Math.abs(sample.z)).toBeLessThan(1e-6);
      }
    }
  });

  it('returns a safe fallback for a missing route', () => {
    expect(sampleRoute(ROUTES, { id: 9, routeIndex: 99, distance: 10, speed: 8 })).toEqual({
      x: 0,
      z: 0,
      heading: 0,
    });
  });
});
