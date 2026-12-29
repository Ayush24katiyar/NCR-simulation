// Independent validation of a built MapData JSON file.
// Usage: node tools/map-pipeline/verify-map.mjs <path-to-built-map.json>
//          [--min-buildings N] [--min-roads N] [--min-pois N] [--min-parks N]
//          [--min-route-length N] [--speed-min N] [--speed-max N] [--lane-offset N]

import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { pathToFileURL } from 'node:url';

const BUILDING_KINDS = new Set(['commercial', 'residential', 'education', 'religious', 'industrial', 'other']);
const ROAD_CLASSES = new Set(['major', 'local', 'foot']);
const HEIGHT_SOURCES = new Set(['height', 'levels', 'temporal-2023', 'reference', 'fallback']);
const HEIGHT_CONFIDENCES = new Set(['high', 'medium', 'low']);
const ROAD_KEEP_MARGIN_M = 80;
const COLLIDER_TOLERANCE = 0.02;
const EPS = 1e-6;

const isNum = (value) => typeof value === 'number' && Number.isFinite(value);
const isNonEmptyString = (value) => typeof value === 'string' && value.trim().length > 0;

function parseNumberFlag(name, raw) {
  const value = Number(raw);
  if (raw === undefined || raw === '' || !Number.isFinite(value)) {
    throw new Error(`${name} requires a finite number (got ${JSON.stringify(raw)})`);
  }
  return value;
}

function parseArgs(argv) {
  const opts = {
    mapPath: undefined,
    minBuildings: 0,
    minRoads: 0,
    minPois: 0,
    minParks: 0,
    minRouteLength: 120,
    speedMin: 6,
    speedMax: 9,
    laneOffset: 2,
  };
  const flags = {
    '--min-buildings': (v) => (opts.minBuildings = parseNumberFlag('--min-buildings', v)),
    '--min-roads': (v) => (opts.minRoads = parseNumberFlag('--min-roads', v)),
    '--min-pois': (v) => (opts.minPois = parseNumberFlag('--min-pois', v)),
    '--min-parks': (v) => (opts.minParks = parseNumberFlag('--min-parks', v)),
    '--min-route-length': (v) => (opts.minRouteLength = parseNumberFlag('--min-route-length', v)),
    '--speed-min': (v) => (opts.speedMin = parseNumberFlag('--speed-min', v)),
    '--speed-max': (v) => (opts.speedMax = parseNumberFlag('--speed-max', v)),
    '--lane-offset': (v) => (opts.laneOffset = parseNumberFlag('--lane-offset', v)),
  };

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    if (arg.startsWith('--')) {
      let name = arg;
      let value;
      const eq = arg.indexOf('=');
      if (eq >= 0) {
        name = arg.slice(0, eq);
        value = arg.slice(eq + 1);
      } else {
        value = argv[++i];
      }
      if (!Object.hasOwn(flags, name)) throw new Error(`Unknown option ${name}`);
      flags[name](value);
    } else if (opts.mapPath === undefined) {
      opts.mapPath = arg;
    } else {
      throw new Error(`Unexpected argument ${arg}`);
    }
  }
  if (!opts.mapPath) {
    throw new Error(
      'Missing <path-to-built-map.json>. Usage: node tools/map-pipeline/verify-map.mjs <path> [--min-buildings N] [--min-roads N] [--min-pois N] [--min-parks N]',
    );
  }
  return opts;
}

function ringArea(points) {
  let sum = 0;
  for (let i = 0; i < points.length; i++) {
    const a = points[i];
    const b = points[(i + 1) % points.length];
    sum += a[0] * b[1] - b[0] * a[1];
  }
  return Math.abs(sum) / 2;
}

function closedLength(points) {
  let length = 0;
  for (let i = 0; i < points.length; i++) {
    const a = points[i];
    const b = points[(i + 1) % points.length];
    length += Math.hypot(b[0] - a[0], b[1] - a[1]);
  }
  return length;
}

/**
 * Validate a parsed MapData object. Returns { errors, counts, summary }.
 * Pure, dependency-free and independent of the build implementation.
 */
export function verifyMapData(map, opts = {}) {
  const options = {
    minBuildings: 0,
    minRoads: 0,
    minPois: 0,
    minParks: 0,
    minRouteLength: 120,
    speedMin: 6,
    speedMax: 9,
    laneOffset: 2,
    ...opts,
  };
  const errors = [];
  const fail = (message) => errors.push(message);

  // ----- No NaN / Infinity anywhere in the document -------------------------
  const stack = [['$', map]];
  while (stack.length > 0) {
    const [path, value] = stack.pop();
    if (typeof value === 'number') {
      if (!Number.isFinite(value)) fail(`${path}: non-finite number (${value})`);
    } else if (Array.isArray(value)) {
      for (let i = 0; i < value.length; i++) stack.push([`${path}[${i}]`, value[i]]);
    } else if (value && typeof value === 'object') {
      for (const [key, child] of Object.entries(value)) stack.push([`${path}.${key}`, child]);
    }
  }

  if (!map || typeof map !== 'object' || Array.isArray(map)) {
    fail('root: expected a MapData object');
    return { errors, counts: { buildings: 0, roads: 0, pois: 0, routes: 0, parks: 0 }, routeEdgePoints: 0 };
  }

  const asArray = (name) => {
    if (!Array.isArray(map[name])) {
      fail(`${name}: expected an array`);
      return [];
    }
    return map[name];
  };
  const buildings = asArray('buildings');
  const roads = asArray('roads');
  const pois = asArray('pois');
  const routes = asArray('routes');
  const parks = asArray('parks');
  const counts = {
    buildings: buildings.length,
    roads: roads.length,
    pois: pois.length,
    routes: routes.length,
    parks: parks.length,
  };

  const finitePoint = (point, label) => {
    if (!Array.isArray(point) || point.length !== 2) {
      fail(`${label}: expected [x, z]`);
      return false;
    }
    if (!isNum(point[0]) || !isNum(point[1])) {
      fail(`${label}: point coordinates must be finite numbers`);
      return false;
    }
    return true;
  };

  // ----- meta ---------------------------------------------------------------
  const meta = map.meta;
  let origin = null;
  let bbox = null;
  if (!meta || typeof meta !== 'object' || Array.isArray(meta)) {
    fail('meta: expected an object');
  } else {
    if (!isNonEmptyString(meta.name)) fail('meta.name: expected a non-empty string');
    if (typeof meta.attribution !== 'string' || !meta.attribution.includes('OpenStreetMap')) {
      fail('meta.attribution: must credit OpenStreetMap');
    }
    if (meta.license !== 'ODbL 1.0') fail('meta.license: expected "ODbL 1.0"');
    if (typeof meta.generatedAt !== 'string' || !Number.isFinite(Date.parse(meta.generatedAt))) {
      fail('meta.generatedAt: expected an ISO date string');
    }

    bbox = meta.bbox;
    if (!bbox || typeof bbox !== 'object') {
      fail('meta.bbox: expected an object');
    } else {
      for (const key of ['south', 'west', 'north', 'east']) {
        if (!isNum(bbox[key])) fail(`meta.bbox.${key}: expected a finite number`);
      }
      if (isNum(bbox.south) && isNum(bbox.north) && !(bbox.south < bbox.north)) {
        fail('meta.bbox: south must be less than north');
      }
      if (isNum(bbox.west) && isNum(bbox.east) && !(bbox.west < bbox.east)) {
        fail('meta.bbox: west must be less than east');
      }
    }

    origin = meta.origin;
    if (!origin || typeof origin !== 'object') {
      fail('meta.origin: expected an object { lat, lon }');
    } else {
      if (!isNum(origin.lat) || !isNum(origin.lon)) {
        fail('meta.origin: lat/lon must be finite numbers');
      } else if (bbox) {
        if (origin.lat < bbox.south || origin.lat > bbox.north || origin.lon < bbox.west || origin.lon > bbox.east) {
          fail('meta.origin: must lie inside meta.bbox');
        }
      }
    }

    const metaCounts = meta.counts;
    if (!metaCounts || typeof metaCounts !== 'object') {
      fail('meta.counts: expected an object');
    } else {
      for (const key of ['buildings', 'roads', 'pois', 'routes', 'parks']) {
        if (metaCounts[key] !== counts[key]) {
          fail(`meta.counts.${key}: ${metaCounts[key]} does not match ${counts[key]} array entries`);
        }
      }
    }
  }

  // ----- bounds -------------------------------------------------------------
  const bounds = map.bounds;
  let boundsOk = false;
  if (!bounds || typeof bounds !== 'object') {
    fail('bounds: expected an object');
  } else {
    const keys = ['minX', 'maxX', 'minZ', 'maxZ'];
    const finite = keys.every((key) => isNum(bounds[key]));
    if (!finite) {
      fail('bounds: minX/maxX/minZ/maxZ must be finite numbers');
    } else {
      if (!(bounds.minX < bounds.maxX)) fail('bounds: minX must be less than maxX');
      if (!(bounds.minZ < bounds.maxZ)) fail('bounds: minZ must be less than maxZ');
      if (!(bounds.minX < 0 && bounds.maxX > 0)) fail('bounds: x range must straddle the origin (0)');
      if (!(bounds.minZ < 0 && bounds.maxZ > 0)) fail('bounds: z range must straddle the origin (0)');
      boundsOk = true;
    }
  }
  const inBounds = (x, z, margin = 0) =>
    boundsOk &&
    x >= bounds.minX - margin &&
    x <= bounds.maxX + margin &&
    z >= bounds.minZ - margin &&
    z <= bounds.maxZ + margin;
  const strictlyInBounds = (x, z) =>
    boundsOk &&
    x >= bounds.minX - EPS &&
    x <= bounds.maxX + EPS &&
    z >= bounds.minZ - EPS &&
    z <= bounds.maxZ + EPS;

  // ----- buildings ----------------------------------------------------------
  const buildingIds = new Set();
  for (const building of buildings) {
    if (!building || typeof building !== 'object') {
      fail('buildings: entry is not an object');
      continue;
    }
    const label = `building ${building.id}`;
    if (!isNonEmptyString(building.id)) fail('building: missing id');
    else if (buildingIds.has(building.id)) fail(`${label}: duplicate id`);
    else buildingIds.add(building.id);

    if (!BUILDING_KINDS.has(building.kind)) fail(`${label}: unknown kind ${JSON.stringify(building.kind)}`);
    if (building.name !== undefined && !isNonEmptyString(building.name)) fail(`${label}: name must be non-empty`);
    if (building.heightSource !== undefined && !HEIGHT_SOURCES.has(building.heightSource)) {
      fail(`${label}: unknown heightSource ${JSON.stringify(building.heightSource)}`);
    }
    if (!isNum(building.height) || building.height < 3 || building.height > 350) {
      fail(`${label}: height must be finite and in 3..350 m (got ${building.height})`);
    }
    if (building.storeys !== undefined && (!isNum(building.storeys) || !(building.storeys > 0))) {
      fail(`${label}: storeys must be a positive finite number when present (got ${building.storeys})`);
    }
    if (building.archetype !== undefined && !isNonEmptyString(building.archetype)) {
      fail(`${label}: archetype must be a non-empty string when present`);
    }
    if (building.heightConfidence !== undefined && !HEIGHT_CONFIDENCES.has(building.heightConfidence)) {
      fail(
        `${label}: unknown heightConfidence ${JSON.stringify(building.heightConfidence)} (expected high, medium or low)`,
      );
    }

    const footprint = building.footprint;
    let footprintOk = false;
    if (!Array.isArray(footprint) || footprint.length < 3) {
      fail(`${label}: footprint must have at least 3 points`);
    } else {
      footprintOk = true;
      for (let i = 0; i < footprint.length; i++) {
        if (!finitePoint(footprint[i], `${label} footprint[${i}]`)) footprintOk = false;
      }
      if (footprintOk && !(ringArea(footprint) > 0)) fail(`${label}: footprint area must be > 0`);
    }

    const collider = building.collider;
    if (!Array.isArray(collider) || collider.length !== 4 || !collider.every(isNum)) {
      fail(`${label}: collider must be [minX, minZ, maxX, maxZ] finite numbers`);
    } else {
      const [minX, minZ, maxX, maxZ] = collider;
      if (!(minX < maxX)) fail(`${label}: collider minX must be < maxX`);
      if (!(minZ < maxZ)) fail(`${label}: collider minZ must be < maxZ`);
      if (boundsOk) {
        if (
          minX < bounds.minX - EPS ||
          maxX > bounds.maxX + EPS ||
          minZ < bounds.minZ - EPS ||
          maxZ > bounds.maxZ + EPS
        ) {
          fail(`${label}: collider must be clipped to bounds`);
        }
      }
      if (footprintOk) {
        const xs = footprint.map((p) => p[0]);
        const zs = footprint.map((p) => p[1]);
        const expected = boundsOk
          ? [
              Math.max(bounds.minX, Math.min(...xs)),
              Math.max(bounds.minZ, Math.min(...zs)),
              Math.min(bounds.maxX, Math.max(...xs)),
              Math.min(bounds.maxZ, Math.max(...zs)),
            ]
          : [Math.min(...xs), Math.min(...zs), Math.max(...xs), Math.max(...zs)];
        for (let i = 0; i < 4; i++) {
          if (Math.abs(collider[i] - expected[i]) > COLLIDER_TOLERANCE) {
            fail(
              `${label}: collider[${i}] ${collider[i]} differs from footprint bbox clipped to bounds ${expected[i]}`,
            );
          }
        }
      }
    }
  }

  // ----- roads --------------------------------------------------------------
  const roadIds = new Set();
  for (const road of roads) {
    if (!road || typeof road !== 'object') {
      fail('roads: entry is not an object');
      continue;
    }
    const label = `road ${road.id}`;
    if (!isNonEmptyString(road.id)) fail('road: missing id');
    else if (roadIds.has(road.id)) fail(`${label}: duplicate id`);
    else roadIds.add(road.id);

    if (!ROAD_CLASSES.has(road.class)) fail(`${label}: unknown class ${JSON.stringify(road.class)}`);
    if (!isNum(road.width) || !(road.width > 0) || road.width > 40) {
      fail(`${label}: width must be finite and in 0..40 m (got ${road.width})`);
    }
    if (road.name !== undefined && !isNonEmptyString(road.name)) fail(`${label}: name must be non-empty`);

    if (!Array.isArray(road.points) || road.points.length < 2) {
      fail(`${label}: points must have at least 2 entries`);
    } else {
      let anyInside = false;
      for (let i = 0; i < road.points.length; i++) {
        const point = road.points[i];
        if (!finitePoint(point, `${label} points[${i}]`)) continue;
        if (boundsOk && !inBounds(point[0], point[1], ROAD_KEEP_MARGIN_M + COLLIDER_TOLERANCE)) {
          fail(`${label} points[${i}]: more than ${ROAD_KEEP_MARGIN_M} m outside bounds`);
        }
        if (strictlyInBounds(point[0], point[1])) anyInside = true;
      }
      if (boundsOk && !anyInside) fail(`${label}: no point lies inside bounds`);
    }
  }

  // ----- POIs ---------------------------------------------------------------
  const poiIds = new Set();
  for (const poi of pois) {
    if (!poi || typeof poi !== 'object') {
      fail('pois: entry is not an object');
      continue;
    }
    const label = `poi ${poi.id}`;
    if (!isNonEmptyString(poi.id)) fail('poi: missing id');
    else if (poiIds.has(poi.id)) fail(`${label}: duplicate id`);
    else poiIds.add(poi.id);

    if (!isNonEmptyString(poi.name)) fail(`${label}: name must be a non-empty string`);
    if (!isNonEmptyString(poi.kind)) fail(`${label}: kind must be a non-empty string`);
    if (!isNum(poi.x) || !isNum(poi.z)) {
      fail(`${label}: x/z must be finite numbers`);
    } else if (boundsOk && !strictlyInBounds(poi.x, poi.z)) {
      fail(`${label}: outside bounds`);
    }
  }

  // ----- routes -------------------------------------------------------------
  const routeIds = new Set();
  let routeEdgePoints = 0;
  const maxGap = Math.max(12, 2 * options.laneOffset + 2);
  for (const route of routes) {
    if (!route || typeof route !== 'object') {
      fail('routes: entry is not an object');
      continue;
    }
    const label = `route ${route.id}`;
    if (!isNonEmptyString(route.id)) fail('route: missing id');
    else if (routeIds.has(route.id)) fail(`${label}: duplicate id`);
    else routeIds.add(route.id);

    if (!Array.isArray(route.points) || route.points.length < 3) {
      fail(`${label}: points must have at least 3 entries`);
    } else {
      let pointsOk = true;
      for (let i = 0; i < route.points.length; i++) {
        if (!finitePoint(route.points[i], `${label} points[${i}]`)) {
          pointsOk = false;
          continue;
        }
        if (boundsOk && !strictlyInBounds(route.points[i][0], route.points[i][1])) {
          fail(`${label} points[${i}]: outside bounds`);
        }
        if (
          boundsOk &&
          (route.points[i][0] === bounds.minX ||
            route.points[i][0] === bounds.maxX ||
            route.points[i][1] === bounds.minZ ||
            route.points[i][1] === bounds.maxZ)
        ) {
          routeEdgePoints++;
        }
      }
      if (pointsOk) {
        const first = route.points[0];
        const last = route.points[route.points.length - 1];
        const gap = Math.hypot(last[0] - first[0], last[1] - first[1]);
        if (gap > maxGap + EPS) {
          fail(`${label}: loop closing gap ${gap.toFixed(2)} m exceeds ${maxGap.toFixed(2)} m`);
        }
        const length = closedLength(route.points);
        if (!(length > options.minRouteLength)) {
          fail(`${label}: loop length ${length.toFixed(1)} m is not > ${options.minRouteLength} m`);
        }
      }
    }

    if (
      !isNum(route.speed) ||
      route.speed < options.speedMin - EPS ||
      route.speed > options.speedMax + EPS
    ) {
      fail(
        `${label}: speed must be finite and in [${options.speedMin}, ${options.speedMax}] m/s (got ${route.speed})`,
      );
    }
  }

  // ----- parks --------------------------------------------------------------
  const parkIds = new Set();
  for (const park of parks) {
    if (!park || typeof park !== 'object') {
      fail('parks: entry is not an object');
      continue;
    }
    const label = `park ${park.id}`;
    if (!isNonEmptyString(park.id)) fail('park: missing id');
    else if (parkIds.has(park.id)) fail(`${label}: duplicate id`);
    else parkIds.add(park.id);

    if (park.name !== undefined && !isNonEmptyString(park.name)) fail(`${label}: name must be non-empty`);
    if (!Array.isArray(park.footprint) || park.footprint.length < 3) {
      fail(`${label}: footprint must have at least 3 points`);
    } else {
      let ok = true;
      for (let i = 0; i < park.footprint.length; i++) {
        if (!finitePoint(park.footprint[i], `${label} footprint[${i}]`)) ok = false;
      }
      if (ok && !(ringArea(park.footprint) > 0)) fail(`${label}: footprint area must be > 0`);
    }
  }

  // ----- spawn --------------------------------------------------------------
  const spawn = map.spawn;
  if (!spawn || typeof spawn !== 'object') {
    fail('spawn: expected an object');
  } else {
    if (!isNum(spawn.x) || !isNum(spawn.z)) {
      fail('spawn: x/z must be finite numbers');
    } else if (boundsOk && !strictlyInBounds(spawn.x, spawn.z)) {
      fail('spawn: outside bounds');
    }
    if (!isNum(spawn.heading)) fail('spawn: heading must be a finite number');
    if (isNum(spawn.x) && isNum(spawn.z)) {
      for (const building of buildings) {
        const collider = building?.collider;
        if (!Array.isArray(collider) || collider.length !== 4 || !collider.every(isNum)) continue;
        const [minX, minZ, maxX, maxZ] = collider;
        if (
          spawn.x > minX - 1.1 &&
          spawn.x < maxX + 1.1 &&
          spawn.z > minZ - 1.1 &&
          spawn.z < maxZ + 1.1
        ) {
          fail(`spawn: inside building ${building.id} collider expanded by 1.1 m`);
        }
      }
    }
  }

  // ----- minimum counts -----------------------------------------------------
  if (counts.buildings < options.minBuildings) {
    fail(`buildings: ${counts.buildings} < minimum ${options.minBuildings}`);
  }
  if (counts.roads < options.minRoads) fail(`roads: ${counts.roads} < minimum ${options.minRoads}`);
  if (counts.pois < options.minPois) fail(`pois: ${counts.pois} < minimum ${options.minPois}`);
  if (counts.parks < options.minParks) fail(`parks: ${counts.parks} < minimum ${options.minParks}`);

  return { errors, counts, routeEdgePoints };
}

export async function runVerifyCli(argv = process.argv.slice(2)) {
  let opts;
  try {
    opts = parseArgs(argv);
  } catch (error) {
    console.error(`[map:verify] ${error instanceof Error ? error.message : String(error)}`);
    process.exitCode = 1;
    return;
  }

  const mapPath = resolve(process.cwd(), opts.mapPath);
  let map;
  try {
    const text = await readFile(mapPath, 'utf8');
    map = JSON.parse(text);
  } catch (error) {
    console.error(`[map:verify] FAIL ${mapPath}: ${error instanceof Error ? error.message : String(error)}`);
    process.exitCode = 1;
    return;
  }

  const { errors, counts, routeEdgePoints = 0 } = verifyMapData(map, opts);
  const status = errors.length === 0 ? 'PASS' : 'FAIL';
  const out = errors.length === 0 ? console.log : console.error;
  out(`[map:verify] ${status} ${mapPath}`);
  out(
    `[map:verify] counts: buildings ${counts.buildings}, roads ${counts.roads}, pois ${counts.pois}, routes ${counts.routes}, parks ${counts.parks}`,
  );
  console.log(
    `[map:verify] ${routeEdgePoints > 0 ? 'warning' : 'info'}: ${routeEdgePoints} route point(s) on bounds edges (informational, not a failure)`,
  );
  if (errors.length > 0) {
    const shown = errors.slice(0, 30);
    for (const message of shown) out(`  - ${message}`);
    if (errors.length > shown.length) out(`  ... and ${errors.length - shown.length} more error(s)`);
    process.exitCode = 1;
  }
}

const isMain =
  process.argv[1] !== undefined && import.meta.url === pathToFileURL(resolve(process.argv[1])).href;
if (isMain) await runVerifyCli();
