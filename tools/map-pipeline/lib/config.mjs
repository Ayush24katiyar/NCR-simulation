// Per-sector config loading, slug/path resolution and validation.
// Config files live in tools/map-pipeline/sectors/<slug>.json.

import { existsSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { isAbsolute, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));

export const PIPELINE_DIR = resolve(HERE, '..');
export const REPO_ROOT = resolve(PIPELINE_DIR, '..', '..');
export const SECTORS_DIR = join(PIPELINE_DIR, 'sectors');
export const DATA_DIR = join(PIPELINE_DIR, 'data');
export const REFERENCE_BUILDINGS_PATH = join(PIPELINE_DIR, 'reference', 'buildings.json');
export const TEMPORAL_HEIGHTS_PATH = resolve(
  REPO_ROOT,
  'tools',
  'map-heights',
  'out',
  'temporal-heights-2023.json',
);

export const SLUG_PATTERN = /^[a-z0-9][a-z0-9-]*$/;
export const BBOX_SIDE_WARN_M = 2500;

export const DEFAULT_ROUTING = {
  routeCount: 5,
  minRouteLengthM: 120,
  laneOffsetM: 2,
  speedMin: 6,
  speedMax: 9,
  strategy: 'legacy',
};

export const ROUTING_STRATEGIES = new Set(['legacy', 'in-bounds']);

export const DEFAULT_PARK_MAX_AREA_M2 = 250000;

const isFiniteNumber = (value) => typeof value === 'number' && Number.isFinite(value);

export function rawPathForSlug(slug) {
  return join(DATA_DIR, `${slug}.raw.json`);
}

/** Resolve a config output path (written in configs relative to the repo root). */
export function resolveOutputPath(config) {
  return resolve(REPO_ROOT, config.output);
}

/**
 * Resolve a CLI <slug-or-config> argument to an absolute config file path.
 * Accepts a path to a JSON config, an exact slug, or sector62 <-> sector-62.
 */
export function resolveConfigPath(input, cwd = process.cwd()) {
  const value = typeof input === 'string' ? input.trim() : '';
  if (!value) {
    throw new Error(
      'Missing <slug-or-config>. Usage: <slug> (e.g. sector18) or a path to tools/map-pipeline/sectors/<slug>.json',
    );
  }

  const candidates = [];
  const looksLikePath = value.endsWith('.json') || value.includes('/') || value.includes('\\');
  if (looksLikePath) {
    candidates.push(resolve(cwd, value));
    if (!isAbsolute(value)) candidates.push(resolve(REPO_ROOT, value));
  } else {
    const slugs = [value];
    if (/^sector\d+$/.test(value)) slugs.push(value.replace(/^sector/, 'sector-'));
    if (/^sector-\d+$/.test(value)) slugs.push(value.replace(/^sector-/, 'sector'));
    for (const slug of slugs) candidates.push(join(SECTORS_DIR, `${slug}.json`));
    candidates.push(resolve(cwd, value));
    candidates.push(resolve(cwd, `${value}.json`));
  }

  const seen = new Set();
  for (const candidate of candidates) {
    if (seen.has(candidate)) continue;
    seen.add(candidate);
    if (existsSync(candidate)) return candidate;
  }

  throw new Error(
    `Sector config not found for "${value}". Looked for:\n${[...seen]
      .map((candidate) => `  - ${candidate}`)
      .join('\n')}\nAdd a config at tools/map-pipeline/sectors/<slug>.json.`,
  );
}

function approxBboxSizeMetres(bbox) {
  const midLat = ((bbox.south + bbox.north) / 2) * (Math.PI / 180);
  const heightM = (bbox.north - bbox.south) * 110574;
  const widthM = (bbox.east - bbox.west) * 111320 * Math.cos(midLat);
  return { widthM, heightM };
}

/**
 * Validate and normalize a raw sector config object.
 * Throws an Error with a clear message on invalid config.
 * Returns { config, warnings }.
 */
export function validateSectorConfig(raw, label = 'sector config') {
  const fail = (message) => {
    throw new Error(`Invalid ${label}: ${message}`);
  };
  if (!raw || typeof raw !== 'object' || Array.isArray(raw)) fail('expected a JSON object');

  const warnings = [];

  if (typeof raw.slug !== 'string' || !SLUG_PATTERN.test(raw.slug)) {
    fail(`slug must match ${SLUG_PATTERN} (got ${JSON.stringify(raw.slug)})`);
  }
  const slug = raw.slug;

  if (typeof raw.name !== 'string' || raw.name.trim().length === 0) {
    fail('name must be a non-empty string');
  }
  const name = raw.name.trim();

  if (raw.sectorId !== undefined && !isFiniteNumber(raw.sectorId)) {
    fail('sectorId must be a finite number when present');
  }

  const bboxRaw = raw.bbox;
  if (!bboxRaw || typeof bboxRaw !== 'object') fail('bbox must be an object { south, west, north, east }');
  for (const key of ['south', 'west', 'north', 'east']) {
    if (!isFiniteNumber(bboxRaw[key])) fail(`bbox.${key} must be a finite number`);
  }
  const bbox = {
    south: bboxRaw.south,
    west: bboxRaw.west,
    north: bboxRaw.north,
    east: bboxRaw.east,
  };
  if (!(bbox.south < bbox.north)) fail('bbox.south must be less than bbox.north');
  if (!(bbox.west < bbox.east)) fail('bbox.west must be less than bbox.east');
  if (bbox.south < -90 || bbox.north > 90 || bbox.west < -180 || bbox.east > 180) {
    fail('bbox coordinates are outside valid lat/lon ranges');
  }
  const size = approxBboxSizeMetres(bbox);
  if (size.widthM > BBOX_SIDE_WARN_M || size.heightM > BBOX_SIDE_WARN_M) {
    warnings.push(
      `bbox is ${Math.round(size.widthM)} m x ${Math.round(size.heightM)} m (side > ${BBOX_SIDE_WARN_M} m); dense/large sectors may be slow or hit Overpass limits`,
    );
  }

  const originRaw = raw.origin;
  if (!originRaw || typeof originRaw !== 'object') fail('origin must be an object { lat, lon }');
  if (!isFiniteNumber(originRaw.lat) || !isFiniteNumber(originRaw.lon)) {
    fail('origin.lat and origin.lon must be finite numbers');
  }
  if (
    originRaw.lat < bbox.south ||
    originRaw.lat > bbox.north ||
    originRaw.lon < bbox.west ||
    originRaw.lon > bbox.east
  ) {
    fail('origin must be inside bbox');
  }
  const origin = { lat: originRaw.lat, lon: originRaw.lon };

  const spawnRaw = raw.spawn;
  if (!spawnRaw || typeof spawnRaw !== 'object') fail('spawn must be an object { name?, lat, lon, heading? }');
  if (!isFiniteNumber(spawnRaw.lat) || !isFiniteNumber(spawnRaw.lon)) {
    fail('spawn.lat and spawn.lon must be finite numbers');
  }
  if (
    spawnRaw.lat < bbox.south ||
    spawnRaw.lat > bbox.north ||
    spawnRaw.lon < bbox.west ||
    spawnRaw.lon > bbox.east
  ) {
    fail('spawn must be inside bbox');
  }
  const heading = spawnRaw.heading === undefined ? 0 : spawnRaw.heading;
  if (!isFiniteNumber(heading)) fail('spawn.heading must be a finite number');
  if (spawnRaw.name !== undefined && typeof spawnRaw.name !== 'string') {
    fail('spawn.name must be a string when present');
  }
  const spawn = {
    lat: spawnRaw.lat,
    lon: spawnRaw.lon,
    heading,
    ...(spawnRaw.name !== undefined ? { name: spawnRaw.name } : {}),
  };

  let output = `apps/web/public/maps/${slug}.json`;
  if (raw.output !== undefined) {
    if (typeof raw.output !== 'string' || raw.output.trim().length === 0) {
      fail('output must be a non-empty string when present');
    }
    output = raw.output.trim();
  }

  const routingRaw = raw.routing;
  if (routingRaw !== undefined && (typeof routingRaw !== 'object' || routingRaw === null || Array.isArray(routingRaw))) {
    fail('routing must be an object when present');
  }
  const routingIn = routingRaw ?? {};
  const routing = { ...DEFAULT_ROUTING };
  const numericRoutingKeys = ['routeCount', 'minRouteLengthM', 'laneOffsetM', 'speedMin', 'speedMax'];
  for (const key of numericRoutingKeys) {
    if (routingIn[key] === undefined) continue;
    if (!isFiniteNumber(routingIn[key])) fail(`routing.${key} must be a finite number`);
    routing[key] = routingIn[key];
  }
  if (!Number.isInteger(routing.routeCount) || routing.routeCount < 0) {
    fail('routing.routeCount must be a non-negative integer');
  }
  if (!(routing.minRouteLengthM >= 0)) fail('routing.minRouteLengthM must be >= 0');
  if (!(routing.laneOffsetM >= 0)) fail('routing.laneOffsetM must be >= 0');
  if (!(routing.speedMin > 0)) fail('routing.speedMin must be > 0');
  if (!(routing.speedMax >= routing.speedMin)) fail('routing.speedMax must be >= routing.speedMin');

  let strategy = DEFAULT_ROUTING.strategy;
  if (routingIn.strategy !== undefined) {
    if (typeof routingIn.strategy !== 'string' || !ROUTING_STRATEGIES.has(routingIn.strategy)) {
      fail(`routing.strategy must be one of ${[...ROUTING_STRATEGIES].join(', ')}`);
    }
    strategy = routingIn.strategy;
  }
  routing.strategy = strategy;

  if (routingIn.maxCenterlineM !== undefined) {
    if (!isFiniteNumber(routingIn.maxCenterlineM) || !(routingIn.maxCenterlineM > 0)) {
      fail('routing.maxCenterlineM must be a finite number > 0 when present');
    }
    routing.maxCenterlineM = routingIn.maxCenterlineM;
  }

  if (routingIn.excludeService !== undefined && typeof routingIn.excludeService !== 'boolean') {
    fail('routing.excludeService must be a boolean when present');
  }
  // Only meaningful for the in-bounds strategy; legacy ignores it.
  routing.excludeService =
    strategy === 'in-bounds'
      ? (routingIn.excludeService ?? true)
      : false;

  let inferKindsFromLanduse = false;
  if (raw.inferKindsFromLanduse !== undefined) {
    if (typeof raw.inferKindsFromLanduse !== 'boolean') {
      fail('inferKindsFromLanduse must be a boolean when present');
    }
    inferKindsFromLanduse = raw.inferKindsFromLanduse;
  }

  let polygonOverhangMaxM = null;
  if (raw.polygonOverhangMaxM !== undefined && raw.polygonOverhangMaxM !== null) {
    if (!isFiniteNumber(raw.polygonOverhangMaxM) || raw.polygonOverhangMaxM < 0) {
      fail('polygonOverhangMaxM must be a finite number >= 0 or null when present');
    }
    polygonOverhangMaxM = raw.polygonOverhangMaxM;
  }

  let parkMaxAreaM2 = DEFAULT_PARK_MAX_AREA_M2;
  if (raw.parkMaxAreaM2 !== undefined) {
    if (!isFiniteNumber(raw.parkMaxAreaM2) || !(raw.parkMaxAreaM2 > 0)) {
      fail('parkMaxAreaM2 must be a finite number > 0 when present');
    }
    parkMaxAreaM2 = raw.parkMaxAreaM2;
  }

  const config = {
    slug,
    ...(raw.sectorId !== undefined ? { sectorId: raw.sectorId } : {}),
    name,
    bbox,
    origin,
    spawn,
    output,
    routing,
    parkMaxAreaM2,
    inferKindsFromLanduse,
    polygonOverhangMaxM,
  };

  return { config, warnings };
}

/** Read and validate a sector config file. */
export async function loadSectorConfigFile(configPath) {
  let text;
  try {
    text = await readFile(configPath, 'utf8');
  } catch (cause) {
    throw new Error(`Could not read sector config ${configPath}: ${cause instanceof Error ? cause.message : cause}`);
  }
  let raw;
  try {
    raw = JSON.parse(text);
  } catch (cause) {
    throw new Error(`Invalid JSON in sector config ${configPath}: ${cause instanceof Error ? cause.message : cause}`);
  }
  const { config, warnings } = validateSectorConfig(raw, configPath);
  return { config, configPath, warnings };
}

/** Resolve <slug-or-config>, read it, validate it and emit config warnings. */
export async function loadSectorConfig(input, { warn = true, cwd = process.cwd() } = {}) {
  const configPath = resolveConfigPath(input, cwd);
  const { config, warnings } = await loadSectorConfigFile(configPath);
  if (warn) {
    for (const warning of warnings) {
      console.warn(`[map-pipeline] warning: ${config.slug}: ${warning}`);
    }
  }
  return { config, configPath, warnings };
}
