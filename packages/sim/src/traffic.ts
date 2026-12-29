import type { RouteDef, Vec2 } from '@ncr/shared';
import { createRng } from '@ncr/shared';

/**
 * Pure ambient traffic: kinematic cars that loop around closed route loops.
 * Rendering and pooling live in the web app; this module only moves numbers.
 */

export interface TrafficCar {
  id: number;
  routeIndex: number;
  /** Arc length travelled along the route, 0..routeLength. */
  distance: number;
  speed: number;
}

export type TrafficRoute = Pick<RouteDef, 'points'>;

export interface RouteSample {
  x: number;
  z: number;
  heading: number;
}

/** Fixed seed so ambient traffic is identical on every run. */
const TRAFFIC_SEED = 0x18a77a;
const SPEED_JITTER_MIN = 0.85;
const SPEED_JITTER_MAX = 1.15;
const EPSILON = 1e-9;

interface Segment {
  a: Vec2;
  b: Vec2;
  start: number;
  length: number;
}

interface RouteMetrics {
  segments: Segment[];
  length: number;
}

/** Routes are closed loops: the segment from the last point back to the first is implied. */
function measureRoute(points: readonly Vec2[]): RouteMetrics {
  const segments: Segment[] = [];
  let length = 0;
  const count = points.length;
  if (count >= 2) {
    for (let i = 0; i < count; i++) {
      const a = points[i] as Vec2;
      const b = points[(i + 1) % count] as Vec2;
      const segLength = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (segLength <= EPSILON) continue;
      segments.push({ a, b, start: length, length: segLength });
      length += segLength;
    }
  }
  return { segments, length };
}

/** Total loop length in metres (0 for a missing or degenerate route). */
export function routeLength(route: TrafficRoute | undefined): number {
  if (!route) return 0;
  return measureRoute(route.points).length;
}

/**
 * Spread `carsPerRoute` cars evenly along each of `routeCount` routes with
 * deterministic speed and spacing jitter. `routeLengths[i]` is the loop length
 * of route i; routes with no length are skipped.
 */
export function createTraffic(
  routeCount: number,
  carsPerRoute: number,
  routeLengths: readonly number[],
  baseSpeed: number,
): TrafficCar[] {
  const rng = createRng(TRAFFIC_SEED);
  const cars: TrafficCar[] = [];
  const routes = Math.max(0, Math.floor(routeCount));
  const perRoute = Math.max(0, Math.floor(carsPerRoute));

  for (let routeIndex = 0; routeIndex < routes; routeIndex++) {
    const length = routeLengths[routeIndex] ?? 0;
    if (!(length > 0)) continue;
    const spacing = length / perRoute;
    for (let slot = 0; slot < perRoute; slot++) {
      const distance = (spacing * (slot + 0.2 + 0.6 * rng())) % length;
      const speed =
        baseSpeed * (SPEED_JITTER_MIN + (SPEED_JITTER_MAX - SPEED_JITTER_MIN) * rng());
      cars.push({
        id: cars.length,
        routeIndex,
        distance,
        speed: Math.round(speed * 1000) / 1000,
      });
    }
  }

  return cars;
}

/** Advance every car along its route, wrapping around the loop. Returns new objects. */
export function stepTraffic(
  cars: readonly TrafficCar[],
  routes: readonly TrafficRoute[],
  dt: number,
): TrafficCar[] {
  const step = Number.isFinite(dt) && dt > 0 ? dt : 0;
  return cars.map((car) => {
    const length = routeLength(routes[car.routeIndex]);
    if (!(length > 0) || !Number.isFinite(car.distance) || !Number.isFinite(car.speed)) {
      return { ...car };
    }
    let distance = (car.distance + car.speed * step) % length;
    if (distance < 0) distance += length;
    return { ...car, distance };
  });
}

/** World position and heading of a car on its route, wrapping around the loop. */
export function sampleRoute(routes: readonly TrafficRoute[], car: TrafficCar): RouteSample {
  const route = routes[car.routeIndex];
  if (!route || route.points.length === 0) return { x: 0, z: 0, heading: 0 };

  const { segments, length } = measureRoute(route.points);
  if (segments.length === 0 || !(length > 0)) {
    const p = route.points[0] as Vec2;
    return { x: p[0], z: p[1], heading: 0 };
  }

  let distance = Number.isFinite(car.distance) ? car.distance % length : 0;
  if (distance < 0) distance += length;

  for (const segment of segments) {
    if (distance < segment.start + segment.length) {
      const t = (distance - segment.start) / segment.length;
      const dx = segment.b[0] - segment.a[0];
      const dz = segment.b[1] - segment.a[1];
      return {
        x: segment.a[0] + dx * t,
        z: segment.a[1] + dz * t,
        // Same convention as vehicles: forward = (sin heading, cos heading).
        heading: Math.atan2(dx, dz),
      };
    }
  }

  // Distance landed on the wrap point: the start of the first segment.
  const first = segments[0] as Segment;
  return {
    x: first.a[0],
    z: first.a[1],
    heading: Math.atan2(first.b[0] - first.a[0], first.b[1] - first.a[1]),
  };
}
