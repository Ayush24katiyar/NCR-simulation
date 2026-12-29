import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import { projectToWorld } from '@ncr/shared';
import type { MapData, Vec2 } from '@ncr/shared';

const MAP_URL = new URL('../apps/web/public/maps/sector18.json', import.meta.url);
/** Must match SPAWN_LATLON in tools/map-pipeline/build-sector18.mjs. */
const SPAWN_LATLON = { lat: 28.57076, lon: 77.32608 };

function loadMapFile(filename: string): MapData {
  const url = new URL(`../apps/web/public/maps/${filename}`, import.meta.url);
  let text: string;
  try {
    text = readFileSync(url, 'utf8');
  } catch (error) {
    throw new Error(
      `Missing built map at ${fileURLToPath(url)}. Run "npm run map:build" first ` +
        '(and "npm run map:fetch" if tools/map-pipeline/data/sector18.raw.json is absent).',
      { cause: error },
    );
  }
  return JSON.parse(text) as MapData;
}

const map = loadMapFile('sector18.json');

const BUILDING_KINDS = ['commercial', 'residential', 'education', 'religious', 'industrial', 'other'];
const ROAD_CLASSES = ['major', 'local', 'foot'];

function isFiniteNumber(value: unknown): value is number {
  return typeof value === 'number' && Number.isFinite(value);
}

function expectFinitePoint(point: Vec2, label: string): void {
  expect(Array.isArray(point), `${label} is not an array`).toBe(true);
  expect(point, `${label} should be [x, z]`).toHaveLength(2);
  expect(Number.isFinite(point[0]), `${label}.x not finite`).toBe(true);
  expect(Number.isFinite(point[1]), `${label}.z not finite`).toBe(true);
}

function ringArea(points: readonly Vec2[]): number {
  let sum = 0;
  for (let i = 0; i < points.length; i++) {
    const a = points[i]!;
    const b = points[(i + 1) % points.length]!;
    sum += a[0] * b[1] - b[0] * a[1];
  }
  return Math.abs(sum) / 2;
}

function closedLength(points: readonly Vec2[]): number {
  let length = 0;
  for (let i = 0; i < points.length; i++) {
    const a = points[i]!;
    const b = points[(i + 1) % points.length]!;
    length += Math.hypot(b[0] - a[0], b[1] - a[1]);
  }
  return length;
}

function expectInsideBounds(point: Vec2, label: string, tolerance = 0): void {
  const b = map.bounds;
  expect(point[0], `${label}.x below minX`).toBeGreaterThanOrEqual(b.minX - tolerance);
  expect(point[0], `${label}.x above maxX`).toBeLessThanOrEqual(b.maxX + tolerance);
  expect(point[1], `${label}.z below minZ`).toBeGreaterThanOrEqual(b.minZ - tolerance);
  expect(point[1], `${label}.z above maxZ`).toBeLessThanOrEqual(b.maxZ + tolerance);
}

describe('Sector 18 map chunk', () => {
  it('has metadata with attribution, licence and matching counts', () => {
    const { meta } = map;
    expect(meta.name).toBe('Sector 18 / Atta Market');
    expect(meta.attribution).toContain('OpenStreetMap');
    expect(meta.license).toBe('ODbL 1.0');
    expect(Number.isFinite(Date.parse(meta.generatedAt))).toBe(true);
    expect(meta.origin).toEqual({ lat: 28.5705, lon: 77.326 });
    expect(meta.bbox.south).toBeLessThan(meta.bbox.north);
    expect(meta.bbox.west).toBeLessThan(meta.bbox.east);
    expect(meta.counts).toEqual({
      buildings: map.buildings.length,
      roads: map.roads.length,
      pois: map.pois.length,
      routes: map.routes.length,
      parks: map.parks.length,
    });
  });

  it('meets the minimum content counts for the slice', () => {
    expect(map.buildings.length).toBeGreaterThanOrEqual(100);
    expect(map.roads.length).toBeGreaterThanOrEqual(80);
    expect(map.pois.length).toBeGreaterThanOrEqual(50);
    expect(map.routes.length).toBeGreaterThanOrEqual(1);
    expect(map.parks.length).toBeGreaterThanOrEqual(1);
  });

  it('has finite bounds that straddle the origin and sit in the expected ~660 m square', () => {
    const b = map.bounds;
    for (const value of [b.minX, b.maxX, b.minZ, b.maxZ]) {
      expect(isFiniteNumber(value)).toBe(true);
    }
    expect(b.minX).toBeLessThan(0);
    expect(b.maxX).toBeGreaterThan(0);
    expect(b.minZ).toBeLessThan(0);
    expect(b.maxZ).toBeGreaterThan(0);
    expect(b.maxX - b.minX).toBeGreaterThan(600);
    expect(b.maxX - b.minX).toBeLessThan(800);
    expect(b.maxZ - b.minZ).toBeGreaterThan(650);
    expect(b.maxZ - b.minZ).toBeLessThan(850);
  });

  it('places the spawn at the Sector 18 metro using the shared UTM 43N projection', () => {
    expect(isFiniteNumber(map.spawn.x)).toBe(true);
    expect(isFiniteNumber(map.spawn.z)).toBe(true);
    expect(map.spawn.heading).toBe(0);
    expectInsideBounds([map.spawn.x, map.spawn.z], 'spawn');

    // Cross-checks the pipeline's JS projection against packages/shared/src/geo.ts.
    const expected = projectToWorld(SPAWN_LATLON.lat, SPAWN_LATLON.lon, map.meta.origin);
    expect(map.spawn.x).toBeCloseTo(expected.x, 1);
    expect(map.spawn.z).toBeCloseTo(expected.z, 1);
    expect(Math.abs(map.spawn.x - expected.x)).toBeLessThanOrEqual(0.01);
    expect(Math.abs(map.spawn.z - expected.z)).toBeLessThanOrEqual(0.01);
    // North of the origin means negative Z.
    expect(map.spawn.z).toBeLessThan(-20);
    expect(map.spawn.z).toBeGreaterThan(-40);
  });

  it('has valid buildings: unique ids, finite footprints, heights in 3..350 m and clipped colliders', () => {
    const b = map.bounds;
    const ids = new Set<string>();
    for (const building of map.buildings) {
      const label = `building ${building.id}`;
      expect(typeof building.id).toBe('string');
      expect(ids.has(building.id), `duplicate building id ${building.id}`).toBe(false);
      ids.add(building.id);

      expect(BUILDING_KINDS, `${label} kind`).toContain(building.kind);
      if (building.name !== undefined) expect(building.name.trim().length).toBeGreaterThan(0);
      if (building.heightSource !== undefined) {
        expect(['height', 'levels', 'temporal-2023', 'reference', 'fallback']).toContain(
          building.heightSource,
        );
      }

      expect(isFiniteNumber(building.height), `${label} height not finite`).toBe(true);
      expect(building.height, `${label} height below 3 m`).toBeGreaterThanOrEqual(3);
      expect(building.height, `${label} height above 350 m`).toBeLessThanOrEqual(350);

      if (building.heightSource !== 'reference') {
        expect(building.storeys, `${label} storeys only on reference overrides`).toBeUndefined();
        expect(building.archetype, `${label} archetype only on reference overrides`).toBeUndefined();
        expect(
          building.heightConfidence,
          `${label} heightConfidence only on reference overrides`,
        ).toBeUndefined();
      } else {
        if (building.storeys !== undefined) {
          expect(isFiniteNumber(building.storeys) && building.storeys > 0).toBe(true);
        }
        if (building.archetype !== undefined) {
          expect(typeof building.archetype).toBe('string');
          expect(building.archetype.trim().length).toBeGreaterThan(0);
        }
        if (building.heightConfidence !== undefined) {
          expect(['high', 'medium', 'low']).toContain(building.heightConfidence);
        }
      }

      expect(building.footprint.length, `${label} footprint points`).toBeGreaterThanOrEqual(3);
      building.footprint.forEach((point, i) => expectFinitePoint(point, `${label} footprint[${i}]`));
      expect(ringArea(building.footprint), `${label} footprint area`).toBeGreaterThan(0);

      const [minX, minZ, maxX, maxZ] = building.collider;
      for (const value of [minX, minZ, maxX, maxZ]) {
        expect(isFiniteNumber(value), `${label} collider not finite`).toBe(true);
      }
      expect(minX, `${label} collider minX < maxX`).toBeLessThan(maxX);
      expect(minZ, `${label} collider minZ < maxZ`).toBeLessThan(maxZ);
      expect(minX).toBeGreaterThanOrEqual(b.minX);
      expect(maxX).toBeLessThanOrEqual(b.maxX);
      expect(minZ).toBeGreaterThanOrEqual(b.minZ);
      expect(maxZ).toBeLessThanOrEqual(b.maxZ);

      // The collider is the footprint bbox clipped to the world bounds.
      const xs = building.footprint.map((p) => p[0]);
      const zs = building.footprint.map((p) => p[1]);
      expect(Math.abs(minX - Math.max(b.minX, Math.min(...xs)))).toBeLessThanOrEqual(0.02);
      expect(Math.abs(maxX - Math.min(b.maxX, Math.max(...xs)))).toBeLessThanOrEqual(0.02);
      expect(Math.abs(minZ - Math.max(b.minZ, Math.min(...zs)))).toBeLessThanOrEqual(0.02);
      expect(Math.abs(maxZ - Math.min(b.maxZ, Math.max(...zs)))).toBeLessThanOrEqual(0.02);
    }
  });

  it('has valid roads: unique ids, >= 2 finite points, positive widths and known classes', () => {
    const ids = new Set<string>();
    for (const road of map.roads) {
      const label = `road ${road.id}`;
      expect(ids.has(road.id), `duplicate road id ${road.id}`).toBe(false);
      ids.add(road.id);

      expect(ROAD_CLASSES, `${label} class`).toContain(road.class);
      expect(isFiniteNumber(road.width), `${label} width not finite`).toBe(true);
      expect(road.width, `${label} width`).toBeGreaterThan(0);
      expect(road.width, `${label} width`).toBeLessThanOrEqual(40);
      if (road.name !== undefined) expect(road.name.trim().length).toBeGreaterThan(0);

      expect(road.points.length, `${label} points`).toBeGreaterThanOrEqual(2);
      road.points.forEach((point, i) => {
        expectFinitePoint(point, `${label} points[${i}]`);
        expectInsideBounds(point, `${label} points[${i}]`, 80);
      });
      expect(
        road.points.some((point) => {
          const b = map.bounds;
          return (
            point[0] >= b.minX && point[0] <= b.maxX && point[1] >= b.minZ && point[1] <= b.maxZ
          );
        }),
        `${label} has no point inside the bounds`,
      ).toBe(true);
    }
  });

  it('has valid POIs: named, finite, inside bounds and unique', () => {
    const ids = new Set<string>();
    for (const poi of map.pois) {
      const label = `poi ${poi.id}`;
      expect(ids.has(poi.id), `duplicate poi id ${poi.id}`).toBe(false);
      ids.add(poi.id);

      expect(typeof poi.name).toBe('string');
      expect(poi.name.trim().length, `${label} name`).toBeGreaterThan(0);
      expect(typeof poi.kind).toBe('string');
      expect(poi.kind.trim().length, `${label} kind`).toBeGreaterThan(0);
      expect(isFiniteNumber(poi.x), `${label} x not finite`).toBe(true);
      expect(isFiniteNumber(poi.z), `${label} z not finite`).toBe(true);
      expectInsideBounds([poi.x, poi.z], label);
    }
  });

  it('has valid ambient routes: closed loops inside bounds with 6-9 m/s speeds', () => {
    expect(map.routes.length).toBeGreaterThanOrEqual(1);
    expect(map.routes.length).toBeLessThanOrEqual(5);
    const ids = new Set<string>();
    for (const route of map.routes) {
      const label = `route ${route.id}`;
      expect(ids.has(route.id), `duplicate route id ${route.id}`).toBe(false);
      ids.add(route.id);

      expect(route.points.length, `${label} points`).toBeGreaterThanOrEqual(3);
      route.points.forEach((point, i) => {
        expectFinitePoint(point, `${label} points[${i}]`);
        expectInsideBounds(point, `${label} points[${i}]`);
      });
      expect(isFiniteNumber(route.speed), `${label} speed not finite`).toBe(true);
      expect(route.speed, `${label} speed`).toBeGreaterThanOrEqual(6);
      expect(route.speed, `${label} speed`).toBeLessThanOrEqual(9);

      expect(closedLength(route.points), `${label} loop length`).toBeGreaterThan(120);
      const first = route.points[0]!;
      const last = route.points[route.points.length - 1]!;
      // The two lane offsets leave a small gap across the ends of the road.
      expect(Math.hypot(last[0] - first[0], last[1] - first[1])).toBeLessThanOrEqual(12);
    }
  });

  it('contains the curated Sector 18 reference landmarks', () => {
    const waveOne = map.buildings.find((building) => building.id === 'way/906721182');
    expect(waveOne).toBeDefined();
    expect(Math.abs(waveOne!.height - 179)).toBeLessThanOrEqual(0.1);
    expect(waveOne!.heightSource).toBe('reference');
    expect(waveOne!.storeys).toBe(41);
    expect(waveOne!.archetype).toBe('office_tower');
    expect(waveOne!.heightConfidence).toBe('medium');

    // Restored via a reference override that bypasses the 30 m overhang guard.
    const gip = map.buildings.find((building) => building.id === 'way/44819871');
    expect(gip).toBeDefined();
    expect(gip!.height).toBe(22);
    expect(gip!.heightSource).toBe('reference');
    expect(gip!.storeys).toBe(4);
    expect(gip!.archetype).toBe('mall');

    expect(map.buildings.some((building) => building.heightSource === 'temporal-2023')).toBe(true);
  });

  it('has valid park polygons', () => {
    const ids = new Set<string>();
    for (const park of map.parks) {
      const label = `park ${park.id}`;
      expect(ids.has(park.id), `duplicate park id ${park.id}`).toBe(false);
      ids.add(park.id);
      expect(park.footprint.length, `${label} points`).toBeGreaterThanOrEqual(3);
      park.footprint.forEach((point, i) => expectFinitePoint(point, `${label} footprint[${i}]`));
      expect(ringArea(park.footprint), `${label} area`).toBeGreaterThan(0);
    }
  });
});

describe('Curated reference landmarks across corridor maps', () => {
  it('keeps high-rise reference overrides above the old 40 m clamp', () => {
    const celesteMap = loadMapFile('corridor-18-125-e.json');
    const supernovaMap = loadMapFile('corridor-18-125-d.json');
    const iskconMap = loadMapFile('corridor-18-62-c.json');

    const celeste = celesteMap.buildings.find((building) => building.id === 'way/421790973');
    expect(celeste).toBeDefined();
    expect(celeste!.height).toBeCloseTo(121, 1);
    expect(celeste!.heightSource).toBe('reference');

    const europa = celesteMap.buildings.find((building) => building.id === 'way/421790977');
    expect(europa).toBeDefined();
    expect(europa!.height).toBeCloseTo(121, 1);
    expect(europa!.heightSource).toBe('reference');

    const supernova = supernovaMap.buildings.find((building) => building.id === 'way/351621368');
    expect(supernova).toBeDefined();
    expect(Math.abs(supernova!.height - 300)).toBeLessThanOrEqual(0.1);
    expect(supernova!.heightSource).toBe('reference');

    const iskcon = iskconMap.buildings.find((building) => building.id === 'way/351566991');
    expect(iskcon).toBeDefined();
    expect(Math.abs(iskcon!.height - 45)).toBeLessThanOrEqual(0.1);
    expect(iskcon!.heightSource).toBe('reference');

    const tallReferenceHeights = [celeste!.height, supernova!.height, iskcon!.height];
    expect(tallReferenceHeights.some((height) => height > 40)).toBe(true);
  });
});
